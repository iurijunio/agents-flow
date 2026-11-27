"""Turn found commands into a `.agents-flow/config.toml` proposal for the user.

Keys follow `agents_flow/config/model.py`: `test_patterns` (regexes searched in a shell command,
which replace the defaults, so the proposal keeps them), `[format]` and `[lint]` (file extension
to a command line with a `{path}` placeholder).
"""

import json
import re

from agents_flow.config.model import DEFAULT_TEST_PATTERNS
from agents_flow.config.paths import CONFIG_FILE, DATA_FOLDER
from agents_flow.skill_scripts.repo.facts import Command

CONFIG = f"{DATA_FOLDER}/{CONFIG_FILE}"
FILE_COMMANDS = {
    "format": (
        (re.compile(r"\bruff format\b"), {"py": "ruff format {path}"}),
        (re.compile(r"\bblack\b"), {"py": "black {path}"}),
        (re.compile(r"\bprettier\b"), {ext: "npx prettier --write {path}" for ext in ("js", "ts", "tsx")}),
        (re.compile(r"\bgofmt\b"), {"go": "gofmt -w {path}"}),
    ),
    "lint": (
        (re.compile(r"\bruff( check)?\b(?! format)"), {"py": "ruff check {path}"}),
        (re.compile(r"\beslint\b"), {ext: "npx eslint {path}" for ext in ("js", "ts", "tsx")}),
    ),
}


def toml_string(value: str) -> str:
    """A TOML basic string (JSON string escapes are valid TOML escapes)."""
    return json.dumps(value, ensure_ascii=False)


def test_patterns(commands: list[Command]) -> list[str]:
    """The default patterns plus one for each test command they do not match."""
    extra = []
    for command in commands:
        covered = any(re.search(pattern, command.command) for pattern in (*DEFAULT_TEST_PATTERNS, *extra))
        if command.kind == "test" and not covered:
            extra.append(r"\b" + re.escape(command.command).replace("\\ ", " ") + r"\b")
    return [*DEFAULT_TEST_PATTERNS, *extra] if extra else []


def file_commands(commands: list[Command], kind: str) -> dict[str, str]:
    """Extension to command for the tools that the commands of `kind` use."""
    table: dict[str, str] = {}
    for command in (item for item in commands if item.kind == kind):
        for pattern, by_extension in FILE_COMMANDS[kind]:
            if pattern.search(command.command):
                table = {**by_extension, **table}
    return dict(sorted(table.items()))


def proposal_lines(commands: list[Command]) -> list[str]:
    """TOML lines of the proposal; empty when nothing was found."""
    lines = []
    if patterns := test_patterns(commands):
        lines.append("test_patterns = [" + ", ".join(toml_string(item) for item in patterns) + "]")
    for kind in FILE_COMMANDS:
        if table := file_commands(commands, kind):
            lines.extend([f"[{kind}]", *(f"{ext} = {toml_string(line)}" for ext, line in table.items())])
    return lines
