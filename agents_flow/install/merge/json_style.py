"""Read the indent of a JSON file and write data back with it, keeping key order."""

import json
import re

DEFAULT_INDENT = 2
INDENT_PATTERN = re.compile(r"^([ \t]+)\S", re.MULTILINE)


def detect_indent(body: str) -> int | str | None:
    """The indent of the first indented line: a space count, a tab, or None for one-line JSON."""
    if "\n" not in body.strip():
        return None if body.strip() else DEFAULT_INDENT
    match = INDENT_PATTERN.search(body)
    if match is None:
        return DEFAULT_INDENT
    indent = match.group(1)
    return "\t" if indent.startswith("\t") else len(indent)


def dump(data: object, indent: int | str | None) -> str:
    """JSON text in the given indent, non-ASCII kept, with a final new line."""
    return json.dumps(data, indent=indent, ensure_ascii=False) + "\n"
