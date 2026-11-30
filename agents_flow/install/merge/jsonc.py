"""JSON with comments or trailing commas (JSONC): detected, read for checks, never rewritten."""

import json
import re

JSONC_SUFFIX = ".jsonc"
TRAILING_COMMA = re.compile(r",(\s*[}\]])")


def string_end(text: str, start: int) -> int:
    """The index after the closing quote of the string that opens at `start`."""
    index = start + 1
    while index < len(text):
        if text[index] == "\\":
            index += 2
        elif text[index] == '"':
            return index + 1
        else:
            index += 1
    return len(text)


def strip_comments(text: str) -> str:
    """The text without `//` and `/* */` comments outside strings."""
    out: list[str] = []
    index = 0
    while index < len(text):
        if text[index] == '"':
            end = string_end(text, index)
            out.append(text[index:end])
            index = end
        elif text.startswith("//", index):
            end = text.find("\n", index)
            index = len(text) if end < 0 else end
        elif text.startswith("/*", index):
            end = text.find("*/", index + 2)
            index = len(text) if end < 0 else end + 2
        else:
            out.append(text[index])
            index += 1
    return "".join(out)


def loads_jsonc(text: str) -> object:
    """Parse JSONC: comments and trailing commas removed first. Raise ValueError when invalid."""
    return json.loads(TRAILING_COMMA.sub(r"\1", strip_comments(text)))


def is_jsonc(path: str, body: str) -> bool:
    """True for a `.jsonc` file, or a file that parses only once comments are removed."""
    if path.endswith(JSONC_SUFFIX):
        return True
    try:
        json.loads(body)
    except ValueError:
        try:
            loads_jsonc(body)
        except ValueError:
            return False
        return True
    return False
