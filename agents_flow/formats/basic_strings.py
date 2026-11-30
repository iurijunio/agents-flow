"""Double-quoted (basic) strings and plain keys, valid in both YAML and TOML. Standard library only."""

import re
import unicodedata

BOM = "\ufeff"  # byte order mark; tools differ on accepting it, so readers strip it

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
