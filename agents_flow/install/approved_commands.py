"""Commands the user approved in `.agents-flow/config.toml` that join the kit's safe commands.

Lint commands give the words before `{path}`. A test command is stored as a `test_patterns`
regex (`\\b<escaped command>\\b`, as `skill_scripts/repo/proposal.py` writes it); a pattern joins only when it
reads back as exactly one literal command, so the default patterns and hand-written regexes stay
out.
"""

import re

from agents_flow.config.model import DEFAULT_TEST_PATTERNS, Config

PATH_PLACEHOLDER = "{path}"
WORD_BOUNDARY = r"\b"
ESCAPED_CHAR = re.compile(r"\\(.)")


def command_prefix(command: str) -> str:
    """The words before the `{path}` placeholder, or the whole command when it has none."""
    return " ".join(command.split(PATH_PLACEHOLDER, 1)[0].split())


def literal_command(pattern: str) -> str:
    """The command a `\\b<literal>\\b` pattern stands for, or "" when it is any other regex."""
    if not (pattern.startswith(WORD_BOUNDARY) and pattern.endswith(WORD_BOUNDARY)):
        return ""
    middle = pattern[len(WORD_BOUNDARY) : -len(WORD_BOUNDARY)]
    command = ESCAPED_CHAR.sub(r"\1", middle)
    if not command.strip() or spaced(re.escape(command)) != spaced(middle):
        return ""
    return " ".join(command.split())


def spaced(regex: str) -> str:
    """The regex with escaped spaces written as plain spaces (both forms match a space)."""
    return regex.replace("\\ ", " ")


def approved_commands(config: Config) -> tuple[str, ...]:
    """Prefixes of the project's test and lint commands, in config order, without repeats."""
    tests = (
        literal_command(pattern) for pattern in config.test_patterns if pattern not in DEFAULT_TEST_PATTERNS
    )
    lints = (command_prefix(command) for command in config.lint_commands.values())
    return tuple(dict.fromkeys(command for command in (*tests, *lints) if command))
