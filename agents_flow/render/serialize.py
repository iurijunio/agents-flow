"""Write YAML frontmatter and TOML values safely. Standard library only.

Strings are always double-quoted. The escapes used are valid in both YAML and TOML
double-quoted (basic) strings.
"""

import re
import unicodedata

KEY_PATTERN = re.compile(r"[A-Za-z_][A-Za-z0-9_-]*")
NAMED_ESCAPES = {
    "\\": "\\\\",
    '"': '\\"',
    "\n": "\\n",
    "\t": "\\t",
    "\r": "\\r",
    "\b": "\\b",
    "\f": "\\f",
}
UNSAFE_CATEGORIES = frozenset({"Cc", "Cf", "Co", "Cn"})
BMP_MAX = 0xFFFF
YamlValue = str | list[str] | list[dict[str, str]]


def escape_char(char: str, keep: frozenset[str]) -> str:
    """Escape one character unless it is in `keep` or plainly printable."""
    if char in keep:
        return char
    if char in NAMED_ESCAPES:
        return NAMED_ESCAPES[char]
    category = unicodedata.category(char)
    if category == "Cs":
        raise ValueError(f"lone surrogate U+{ord(char):04X} cannot be written")
    if category in UNSAFE_CATEGORIES:
        code = ord(char)
        return f"\\u{code:04X}" if code <= BMP_MAX else f"\\U{code:08X}"
    return char


def escape_basic(text: str, keep: frozenset[str] = frozenset()) -> str:
    """Escape text for a double-quoted YAML or TOML basic string."""
    return "".join(escape_char(char, keep) for char in text)


def quoted(text: str) -> str:
    """Return text as a double-quoted string."""
    return f'"{escape_basic(text)}"'


def checked_key(key: str) -> str:
    """Return the key if it is a plain identifier. Raise ValueError otherwise."""
    if not KEY_PATTERN.fullmatch(key):
        raise ValueError(f"key '{key}' is not a plain identifier")
    return key


def checked_comment(comment: str) -> str:
    """Return the comment if it fits on one line. Raise ValueError otherwise."""
    if "\n" in comment or "\r" in comment:
        raise ValueError("comment must be one line")
    return comment


def yaml_field(key: str, value: YamlValue) -> list[str]:
    """Write a string field, or a list of strings or of string mappings in block style."""
    if isinstance(value, str):
        return [f"{checked_key(key)}: {quoted(value)}"]
    lines = [f"{checked_key(key)}:"]
    for item in value:
        if isinstance(item, str):
            lines.append(f"  - {quoted(item)}")
            continue
        prefix = "  - "
        for item_key, item_value in item.items():
            lines.append(f"{prefix}{checked_key(item_key)}: {quoted(item_value)}")
            prefix = "    "
    return lines


def yaml_frontmatter(comment: str | None, fields: dict[str, YamlValue]) -> str:
    """Write a `---` block whose first line is a YAML comment, when one is given."""
    lines = ["---"] if comment is None else ["---", f"# {checked_comment(comment)}"]
    for key, value in fields.items():
        lines.extend(yaml_field(key, value))
    lines.append("---")
    return "\n".join(lines) + "\n"


def markdown_document(frontmatter: str, body: str) -> str:
    """Join frontmatter and body with one blank line."""
    return f"{frontmatter}\n{body}"


def html_comment(comment: str) -> str:
    """Write a one-line HTML comment. Raise ValueError when the text would close it early."""
    if "--" in comment:
        raise ValueError("HTML comment must not contain '--'")
    return f"<!-- {checked_comment(comment)} -->"


def hash_comment(comment: str) -> str:
    """Write a one-line `#` comment (TOML, YAML and Python)."""
    return f"# {checked_comment(comment)}"


def toml_comment(comment: str) -> str:
    """Write a one-line TOML comment."""
    return hash_comment(comment)


def toml_field(key: str, value: str | bool) -> str:
    """Write a string or boolean key/value pair."""
    if isinstance(value, bool):
        return f"{checked_key(key)} = {'true' if value else 'false'}"
    return f"{checked_key(key)} = {quoted(value)}"


def toml_multiline_field(key: str, value: str) -> str:
    """Write a multi-line basic string. Only newlines stay raw."""
    escaped = escape_basic(value, keep=frozenset({"\n"}))
    return f'{checked_key(key)} = """\n{escaped}"""'


def toml_table(name: str) -> str:
    """Write a table header."""
    return f"[{checked_key(name)}]"
