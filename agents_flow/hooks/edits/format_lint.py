"""Edit check: format and lint only the edited file, with the config commands for its type.

Formatting is silent unless it fails. Lint output is cut to the problem lines and their count.
A missing command or a timeout is logged and skipped, so a broken tool never blocks an edit.
"""

import logging
import subprocess
from dataclasses import dataclass
from pathlib import Path

from agents_flow.hooks.events import Decision, EventKind, HookEvent, ToolKind
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.project_paths import absolute, relative
from agents_flow.hooks.shell_words import words

PATH_PLACEHOLDER = "{path}"
TIMEOUT_SECONDS = 60
MAX_PROBLEM_LINES = 20
LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class CommandRun:
    """Exit code and merged output of one command; `ok` is False when it could not run."""

    ok: bool
    exit_code: int = 0
    output: str = ""


def command_args(template: str, path: Path) -> list[str]:
    """Split the command template and put the file path in place of `{path}`."""
    return [word.replace(PATH_PLACEHOLDER, str(path)) for word in words(template)]


def run_command(template: str, path: Path, root: Path) -> CommandRun:
    """Run one command in the project root without a shell."""
    try:
        done = subprocess.run(
            command_args(template, path),
            cwd=root,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        LOGGER.warning("agents-flow: edit check %r skipped: %s", template, error)
        return CommandRun(ok=False)
    return CommandRun(ok=True, exit_code=done.returncode, output=f"{done.stdout}\n{done.stderr}")


def problem_lines(output: str, path: Path) -> list[str]:
    """Output lines that name the file, else every non-empty line."""
    lines = [line.rstrip() for line in output.splitlines() if line.strip()]
    named = [line for line in lines if path.name in line]
    return named or lines


def report(label: str, lines: list[str], rel: str) -> str:
    """Problem count and the first MAX_PROBLEM_LINES lines."""
    head = f"{label}: {len(lines)} problem line(s) in {rel}:"
    return "\n".join([head, *lines[:MAX_PROBLEM_LINES]])


def check_file(path: Path, rel: str, context: HookContext) -> list[str]:
    """Reports of the format and lint commands for the file's extension; empty when clean."""
    extension = path.suffix.removeprefix(".")
    reports = []
    for label, commands in (
        ("Format", context.config.format_commands),
        ("Lint", context.config.lint_commands),
    ):
        template = commands.get(extension)
        if not template:
            continue
        run = run_command(template, path, context.root)
        if run.ok and run.exit_code != 0:
            reports.append(report(label, problem_lines(run.output, path), rel))
    return reports


def check_edit(event: HookEvent, context: HookContext) -> Decision:
    """PostToolUse handler: format and lint each edited file that still exists."""
    call = event.call
    if event.kind is not EventKind.POST_TOOL or call is None or call.kind is not ToolKind.EDIT:
        return Decision.allow()
    reports = []
    for name in call.paths:
        path = absolute(name, event.cwd)
        if name not in call.deleted and path.is_file():
            reports.extend(check_file(path, relative(name, event.cwd, context.root), context))
    return Decision.inject("\n\n".join(reports)) if reports else Decision.allow()
