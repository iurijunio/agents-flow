"""Line-level reading of a TOML file: table headers, key lines and kit value literals.

The merge edits lines instead of re-serializing, so comments and layout stay. It reads simple
keys (`a.b = value`) and table headers (`[a.b]`); array tables (`[[a]]`) end a table context.
"""

import re

from agents_flow.formats.basic_strings import quoted
from agents_flow.install.merge.result import MergeError

LINE_MARK = "# agents-flow"
HEADER = re.compile(r"^\s*\[([^\[\]]+)\]\s*(#.*)?$")
ARRAY_HEADER = re.compile(r"^\s*\[\[")
KEY_LINE = re.compile(r"^\s*([A-Za-z0-9_\-.\"' ]+?)\s*=")


def key_parts(text: str) -> tuple[str, ...]:
    """The parts of a dotted key, unquoted. Limit: a quoted part that holds a dot splits there;
    the kit's own keys are bare, so a miss only means a project key is not found."""
    return tuple(part.strip().strip("\"'") for part in text.split("."))


def literal(value: object) -> str:
    """A TOML literal for a kit value. Raise MergeError for a type the kit does not write."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        return quoted(value)
    raise MergeError(f"cannot write {value!r} as a TOML value")


def is_kit_line(line: str) -> bool:
    """True for a key line the kit wrote inside a project table."""
    return line.rstrip().endswith(LINE_MARK)


def header_index(lines: list[str], table: tuple[str, ...]) -> int | None:
    """Index of the `[table]` header line, or None."""
    for index, line in enumerate(lines):
        match = HEADER.match(line)
        if match and key_parts(match.group(1)) == table:
            return index
    return None


def key_index(lines: list[str], key: tuple[str, ...]) -> int | None:
    """Index of the line that sets the full key (table header plus dotted key), or None."""
    table: tuple[str, ...] | None = ()
    for index, line in enumerate(lines):
        header = HEADER.match(line)
        if header:
            table = key_parts(header.group(1))
            continue
        if ARRAY_HEADER.match(line):
            table = None
            continue
        match = KEY_LINE.match(line)
        if table is not None and match and (*table, *key_parts(match.group(1))) == key:
            return index
    return None


def kit_line(left: str, value: object) -> str:
    """A key line the kit owns inside a project table."""
    return f"{left.rstrip()} = {literal(value)}  {LINE_MARK}"
