"""Contract rules for skill frontmatter (Agent Skills name rules). Issues read "key: message"."""

import re
from pathlib import Path

from agents_flow.definitions.rules import check_description, check_partials
from agents_flow.definitions.script_commands import check_scripts, check_status
from agents_flow.formats.field_checks import check_keys

SKILL_NAME_PATTERN = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
MAX_SKILL_NAME_LENGTH = 64
SKILL_KEYS = ("name", "description", "partials")
OPTIONAL_SKILL_KEYS = ("scripts", "status")


def check_skill_name(value: object, folder: str) -> list[str]:
    """Name follows the Agent Skills rules and equals the skill folder name."""
    if (
        not isinstance(value, str)
        or len(value) > MAX_SKILL_NAME_LENGTH
        or not SKILL_NAME_PATTERN.fullmatch(value)
    ):
        return ["name: must be 1-64 characters of [a-z0-9-], with no leading, trailing or double '-'"]
    if value != folder:
        return [f"name: '{value}' must equal the folder name '{folder}'"]
    return []


def validate_skill_fields(fields: dict[str, object], folder: str, partials_dir: Path) -> list[str]:
    """Run every skill contract rule and return all issues."""
    issues = check_keys(fields, SKILL_KEYS, OPTIONAL_SKILL_KEYS)
    if "name" in fields:
        issues += check_skill_name(fields["name"], folder)
    if "description" in fields:
        issues += check_description(fields["description"])
    if "partials" in fields:
        issues += check_partials(fields["partials"], partials_dir)
    if "scripts" in fields:
        issues += check_scripts(fields["scripts"])
    if "status" in fields:
        issues += check_status(fields["status"], fields.get("scripts"))
    return issues
