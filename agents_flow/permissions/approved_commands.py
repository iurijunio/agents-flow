"""Commands the user approved in `.agents-flow/config.toml` that join the kit's safe commands.

Lint commands give the words before `{path}`. A test command is stored as a literal
`test_patterns` regex (`agents_flow/config/test_patterns.py`); a pattern joins only when it reads
back as exactly one command, so the default patterns and hand-written regexes stay out.
"""

from agents_flow.config.model import DEFAULT_TEST_PATTERNS, Config
from agents_flow.config.test_patterns import from_pattern

PATH_PLACEHOLDER = "{path}"


def command_prefix(command: str) -> str:
    """The words before the `{path}` placeholder, or the whole command when it has none."""
    return " ".join(command.split(PATH_PLACEHOLDER, 1)[0].split())


def approved_commands(config: Config) -> tuple[str, ...]:
    """Prefixes of the project's test and lint commands, in config order, without repeats."""
    tests = (
        from_pattern(pattern) for pattern in config.test_patterns if pattern not in DEFAULT_TEST_PATTERNS
    )
    lints = (command_prefix(command) for command in config.lint_commands.values())
    return tuple(dict.fromkeys(command for command in (*tests, *lints) if command))
