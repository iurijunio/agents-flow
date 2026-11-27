"""Write YAML frontmatter and TOML values safely. Standard library only.

Strings are always double-quoted. The escapes used are valid in both YAML and TOML
double-quoted (basic) strings; the string and key primitives live in
`agents_flow/formats/basic_strings.py`.
"""

from agents_flow.formats.basic_strings import checked_key, escape_basic, quoted

YamlValue = str | list[str] | list[dict[str, str]]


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
