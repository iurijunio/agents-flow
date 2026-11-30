"""Add accepted items to `.agents-flow/config.toml` text without rewriting the rest of the file.

The file belongs to the user, so the installer never writes it whole (`store.config_text`). It
sets a top-level list key (one line in place of the old value, or before the first table when
absent) and sets keys of a table (in place when the key exists, after the table's last line, or
in a new table at the end); a table value is a string or a boolean. Line endings and a BOM are
kept. The result is parsed back with `store.parse_config_text` before it is returned.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass, field

from agents_flow.config.key_lines import exact_line
from agents_flow.config.model import FORMAT_VERSION
from agents_flow.config.store import parse_config_text, toml_list, toml_pairs
from agents_flow.formats.basic_strings import BOM, checked_key

HEADER = re.compile(r"^\s*\[")
TableValue = str | bool


@dataclass(frozen=True)
class ConfigAdditions:
    """Items to set. `lists`: top-level key -> whole new list. `tables`: table name -> keys."""

    lists: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    tables: Mapping[str, Mapping[str, TableValue]] = field(default_factory=dict)

    @property
    def empty(self) -> bool:
        """True when there is nothing to set."""
        return not self.lists and not any(self.tables.values())


def edited_config(text: str | None, additions: ConfigAdditions) -> str | None:
    """The config text with the additions; the same text when there are none.

    Raise ConfigError when the result is not a valid config.
    """
    if additions.empty:
        return text
    bom = BOM if text and text.startswith(BOM) else ""
    body = (text or f"format_version = {FORMAT_VERSION}\n").removeprefix(BOM)
    newline = "\r\n" if "\r\n" in body else "\n"
    lines = body.splitlines()
    for key, values in additions.lists.items():
        lines = with_list(lines, key, values)
    for table, pairs in additions.tables.items():
        for key, value in pairs.items():
            lines = with_table_key(lines, table, key, value)
    result = bom + newline.join(lines) + newline
    parse_config_text(result)
    return result


def with_list(lines: list[str], key: str, values: tuple[str, ...]) -> list[str]:
    """Set a top-level list key: replace its lines, or insert it before the first table."""
    new = f"{key} = {toml_list(values)}"
    found = exact_line("\n".join(lines), key)
    if found is not None:
        start = found - 1
        return [*lines[:start], new, *lines[array_end(lines, start) + 1 :]]
    first_table = next((index for index, line in enumerate(lines) if HEADER.match(line)), len(lines))
    head = trimmed(lines[:first_table])
    tail = lines[first_table:]
    return [*head, new, *([""] if tail else []), *tail]


def array_end(lines: list[str], start: int) -> int:
    """Index of the line that closes the array value starting at `start` (strings skipped)."""
    depth = 0
    for index in range(start, len(lines)):
        depth += bracket_depth(lines[index].split("=", 1)[1] if index == start else lines[index])
        if depth <= 0:
            return index
    return len(lines) - 1


def bracket_depth(text: str) -> int:
    """Net `[` minus `]` outside quoted strings and comments."""
    depth, quote = 0, ""
    for char in text:
        if quote:
            quote = "" if char == quote else quote
        elif char in "\"'":
            quote = char
        elif char == "#":
            break
        else:
            depth += {"[": 1, "]": -1}.get(char, 0)
    return depth


def pair_line(key: str, value: TableValue) -> str:
    """`key = "value"` for a string, `key = true` or `key = false` for a boolean."""
    if isinstance(value, bool):
        return f"{checked_key(key)} = {'true' if value else 'false'}"
    (line,) = toml_pairs({key: value})
    return line


def with_table_key(lines: list[str], table: str, key: str, value: TableValue) -> list[str]:
    """Set `key` in `[table]`: replace its line, add it after the table, or append the table."""
    line = pair_line(key, value)
    text = "\n".join(lines)
    existing = exact_line(text, f"{table}.{key}")
    if existing is not None:
        return [*lines[: existing - 1], line, *lines[existing:]]
    header = exact_line(text, table)
    if header is None:
        head = trimmed(lines)
        return [*head, *([""] if head else []), f"[{table}]", line]
    end = next((i for i in range(header, len(lines)) if HEADER.match(lines[i])), len(lines))
    while end > header and not lines[end - 1].strip():
        end -= 1
    return [*lines[:end], line, *lines[end:]]


def trimmed(lines: list[str]) -> list[str]:
    """The lines without trailing blank lines."""
    end = len(lines)
    while end and not lines[end - 1].strip():
        end -= 1
    return lines[:end]
