"""The literal test pattern: a `test_patterns` regex that stands for exactly one test command.

`to_pattern` writes `<START><escaped command><END>` with escaped spaces as plain spaces. The bounds
are lookarounds, not word boundaries, so a command that starts or ends with a symbol
(`./gradlew test`, `go test ./...`) still matches. `from_pattern` reads such a pattern back to its
command, or gives "" for any other regex (the default patterns and hand-written ones).
"""

import re

START = r"(?<![\w./-])"
END = r"(?![\w./-])"
ESCAPED_CHAR = re.compile(r"\\(.)")
ESCAPED_SPACE = "\\ "


def spaced(regex: str) -> str:
    """The regex with escaped spaces written as plain spaces (both forms match a space)."""
    return regex.replace(ESCAPED_SPACE, " ")


def to_pattern(command: str) -> str:
    """The regex that finds `command` as whole words in a shell command."""
    return START + spaced(re.escape(command)) + END


def from_pattern(pattern: str) -> str:
    """The command a literal pattern stands for, with single spaces, or "" for any other regex."""
    if not (pattern.startswith(START) and pattern.endswith(END)):
        return ""
    middle = pattern[len(START) : -len(END)]
    command = ESCAPED_CHAR.sub(r"\1", middle)
    if not command.strip() or spaced(re.escape(command)) != spaced(middle):
        return ""
    return " ".join(command.split())
