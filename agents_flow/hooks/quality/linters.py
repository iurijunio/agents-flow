"""External linter as a gate source: the project linter checks the text before it is written.

`[lint_stdin]` maps a file extension to a command that reads the file text from standard input
and names the file with `{path}`. ESLint is the reference: `eslint --stdin --stdin-filename {path}
--format json`. Only errors (severity 2) block; warnings are noise for a gate. A missing command,
a timeout or unparsable output gives no finding, so a broken tool never blocks an edit.
"""

import json
import logging
import os
import re
import subprocess
from pathlib import Path

from agents_flow.hooks.quality.model import Finding
from agents_flow.hooks.shell_words import words

PATH_PLACEHOLDER = "{path}"
TIMEOUT_SECONDS = 60
RULE_PREFIX = "lint:"
DEFAULT_RULE = "lint"
PARSE_ERROR_RULE = "parse-error"
"""A syntax error the linter could not attribute to a rule."""
ERROR_SEVERITY = 2
LINE_PATTERN = re.compile(r"^(?P<path>.+?):(?P<line>\d+):(?:\d+:)?\s*(?P<message>.+)$")
LOGGER = logging.getLogger(__name__)


def command_args(template: str, path: Path) -> list[str]:
    """Split the command template and put the file path in place of `{path}`."""
    return [word.replace(PATH_PLACEHOLDER, str(path)) for word in words(template)]


def run_linter(template: str, path: Path, text: str, root: Path) -> str | None:
    """Standard output of the linter for `text`, or None when it could not run."""
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    try:
        done = subprocess.run(
            command_args(template, path),
            cwd=root,
            input=text,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
            check=False,
            creationflags=flags,
        )
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        LOGGER.warning("agents-flow: gate linter %r skipped: %s", template, error)
        return None
    return done.stdout


def parse_rule(message: dict[str, object]) -> str:
    """Rule name for an error without `ruleId`: a parse error keeps its own name."""
    if message.get("fatal") is True:
        return PARSE_ERROR_RULE
    text = message.get("message")
    if isinstance(text, str) and text.startswith("Parsing error"):
        return PARSE_ERROR_RULE
    return DEFAULT_RULE


def json_messages(output: str) -> list[tuple[int, str]] | None:
    """(line, rule) of every error in ESLint JSON output; None when the output is not JSON."""
    try:
        data = json.loads(output)
    except json.JSONDecodeError:  # swallow: None tells the caller the output is not JSON
        return None
    items = data if isinstance(data, list) else [data]
    found: list[tuple[int, str]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        messages = item.get("messages")
        if not isinstance(messages, list):
            continue
        for message in messages:
            if not isinstance(message, dict):
                continue
            severity = message.get("severity", ERROR_SEVERITY)
            if not isinstance(severity, int) or severity < ERROR_SEVERITY:
                continue
            line = message.get("line", 1)
            rule = message.get("ruleId") or parse_rule(message)
            found.append((line if isinstance(line, int) and line > 0 else 1, str(rule)))
    return found


def text_messages(output: str) -> list[tuple[int, str]]:
    """(line, rule) of `file:line:column: message` output, the fallback for non-JSON linters."""
    found: list[tuple[int, str]] = []
    for raw in output.splitlines():
        match = LINE_PATTERN.match(raw.strip())
        if match:
            found.append((int(match.group("line")), DEFAULT_RULE))
    return found


def parsed_messages(output: str) -> list[tuple[int, str]]:
    """Errors of the linter output, JSON first and plain text second."""
    found = json_messages(output)
    return found if found is not None else text_messages(output)


def lint_findings(path: str, text: str, template: str, root: Path) -> list[Finding]:
    """One finding per error the project linter reports for `text`; empty when it stays quiet."""
    output = run_linter(template, root / path, text, root)
    if not output:
        return []
    return sorted(
        {Finding(path, line, f"{RULE_PREFIX}{rule}", 1, 0) for line, rule in parsed_messages(output)},
        key=lambda item: (item.line, item.rule),
    )
