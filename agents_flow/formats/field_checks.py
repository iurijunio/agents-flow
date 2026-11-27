"""Frontmatter checks shared by agent, skill and path rule files. Issues read "key: message"."""

import re

NAME_PATTERN = re.compile(r"[a-z0-9-]{1,64}")


def check_keys(
    fields: dict[str, object], required: tuple[str, ...], optional: tuple[str, ...] = ()
) -> list[str]:
    """Report missing required keys and keys that are neither required nor optional."""
    issues = [f"{key}: required key is missing" for key in required if key not in fields]
    unknown = sorted(set(fields) - set(required) - set(optional))
    return issues + [f"{key}: unknown key" for key in unknown]


def check_name(value: object, stem: str) -> list[str]:
    """Name matches the pattern and equals the file stem."""
    if not isinstance(value, str) or not NAME_PATTERN.fullmatch(value):
        return ["name: must be 1-64 characters of [a-z0-9-]"]
    if value != stem:
        return [f"name: '{value}' must equal the file stem '{stem}'"]
    return []
