"""Contract rules for definition frontmatter. Each check returns issues as "key: message"."""

from enum import StrEnum
from pathlib import Path

from agents_flow.definitions.model import MAIN_AGENT_NAME, Access, Role, Tier
from agents_flow.formats.field_checks import NAME_PATTERN, check_keys, check_name

MAX_DESCRIPTION_LENGTH = 1024
AGENT_KEYS = ("name", "description", "tier", "access", "partials")
OPTIONAL_AGENT_KEYS = ("role", "ask_before")


def check_description(value: object) -> list[str]:
    """Description is a string of 1 to 1024 characters."""
    if not isinstance(value, str) or not value.strip():
        return ["description: must be a non-empty string"]
    if len(value) > MAX_DESCRIPTION_LENGTH:
        return [f"description: has {len(value)} characters (max {MAX_DESCRIPTION_LENGTH})"]
    return []


def check_choice(key: str, value: object, choices: type[StrEnum]) -> list[str]:
    """Value is one of the enum values."""
    allowed = [member.value for member in choices]
    if value in allowed:
        return []
    return [f"{key}: '{value}' is not one of {', '.join(allowed)}"]


def partial_path(partials_dir: Path, name: str) -> Path:
    """File that holds the partial `name`."""
    return partials_dir / f"{name}.md"


def check_partials(value: object, partials_dir: Path) -> list[str]:
    """Partials is a list of names, each with a file in the partials folder."""
    if not isinstance(value, list):
        return ["partials: must be a list of names"]
    issues = []
    for item in value:
        if not isinstance(item, str) or not NAME_PATTERN.fullmatch(item):
            issues.append(f"partials: '{item}' is not a valid partial name")
        elif not partial_path(partials_dir, item).is_file():
            issues.append(f"partials: '{item}' has no file {partial_path(partials_dir, item)}")
    return issues


def check_role(fields: dict[str, object]) -> list[str]:
    """`role` is a Role; a main agent has the fixed name; `ask_before` is a main agent's list of names."""
    role = fields.get("role", Role.SUBAGENT.value)
    issues = check_choice("role", role, Role)
    if role == Role.MAIN and fields.get("name") != MAIN_AGENT_NAME:
        issues.append(f"role: a main agent must be named '{MAIN_AGENT_NAME}'")
    if "ask_before" not in fields:
        return issues
    names = fields["ask_before"]
    if role != Role.MAIN:
        issues.append("ask_before: only a main agent has it")
    if not isinstance(names, list) or not all(
        isinstance(n, str) and NAME_PATTERN.fullmatch(n) for n in names
    ):
        issues.append("ask_before: must be a list of agent names")
    return issues


def validate_fields(fields: dict[str, object], stem: str, partials_dir: Path) -> list[str]:
    """Run every contract rule and return all issues."""
    issues = check_keys(fields, AGENT_KEYS, OPTIONAL_AGENT_KEYS) + check_role(fields)
    if "name" in fields:
        issues += check_name(fields["name"], stem)
    if "description" in fields:
        issues += check_description(fields["description"])
    if "tier" in fields:
        issues += check_choice("tier", fields["tier"], Tier)
    if "access" in fields:
        issues += check_choice("access", fields["access"], Access)
    if "partials" in fields:
        issues += check_partials(fields["partials"], partials_dir)
    return issues
