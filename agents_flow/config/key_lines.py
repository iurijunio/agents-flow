"""Find the line of a dotted config key in TOML text, so an error can name where to fix it.

`tomllib` drops positions, so this reads the text again: a `[table]` header line, a `key = ...` line
inside its table, or a dotted `a.b = ...` line. A key that is not found falls back to its parent
(`tiers.claude.fast` -> `tiers.claude` -> `tiers`).
"""

import re

from agents_flow.config.model import ConfigError

HEADER = re.compile(r"^\[\[?\s*([^\]]+?)\s*\]\]?")
ASSIGNMENT = re.compile(r"^([A-Za-z0-9_\-.\"' ]+?)\s*=")


def dotted(raw: str) -> str:
    """A TOML key path with spaces and quotes around its parts removed."""
    return ".".join(part.strip().strip("\"'") for part in raw.split("."))


def exact_line(text: str, key: str) -> int | None:
    """1-based line that defines exactly `key`, or None."""
    table = ""
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        header = HEADER.match(stripped)
        if header:
            table = dotted(header.group(1))
            if table == key:
                return number
            continue
        assignment = ASSIGNMENT.match(stripped)
        if assignment and ".".join(filter(None, (table, dotted(assignment.group(1))))) == key:
            return number
    return None


def key_line(text: str, key: str) -> int | None:
    """Line of `key`, else of its nearest parent, else None."""
    parts = key.split(".")
    for end in range(len(parts), 0, -1):
        found = exact_line(text, ".".join(parts[:end]))
        if found is not None:
            return found
    return None


def located(error: ConfigError, text: str) -> ConfigError:
    """The error with the line of its key added; the same error when it has no key or the line is known."""
    if error.line is not None or not error.key:
        return error
    line = key_line(text, error.key)
    return ConfigError(error.message, error.key, line) if line else error
