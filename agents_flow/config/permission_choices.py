"""`[permissions]` of the project config: read, validated by shape, and written back as TOML lines.

Whether each id in `off` names a rule that may be turned off needs the rules file; that check is
`check_off` in `agents_flow/permissions/project.py`.
"""

from agents_flow.config.model import ConfigError, PermissionChoices
from agents_flow.formats.basic_strings import quoted
from agents_flow.formats.rule_id import RULE_ID

TABLE = "permissions"
KEYS = ("off", "secrets_add", "secrets_except")
OFF_KEY = f"{TABLE}.off"


def off_error(rule_id: str, reason: str) -> ConfigError:
    """The error for an `off` id that cannot be used, keyed for its line."""
    return ConfigError(f"[{TABLE}] off: '{rule_id}' {reason}", OFF_KEY)


def strings(key: str, value: object) -> tuple[str, ...]:
    """A list of non-empty strings, as a tuple."""
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise ConfigError(f"[{TABLE}] {key} must be a list of non-empty strings", f"{TABLE}.{key}")
    return tuple(value)


def parse_choices(value: object) -> PermissionChoices:
    """Validate the `[permissions]` table: known keys, string lists, rule ids in `a-z0-9-`."""
    if not isinstance(value, dict):
        raise ConfigError(f"[{TABLE}] must be a table", TABLE)
    unknown = sorted(set(value) - set(KEYS))
    if unknown:
        raise ConfigError(f"[{TABLE}]: unknown keys {', '.join(unknown)}", f"{TABLE}.{unknown[0]}")
    values = {key: strings(key, value[key]) for key in KEYS if key in value}
    for rule_id in values.get("off", ()):
        if not RULE_ID.fullmatch(rule_id):
            raise off_error(rule_id, "is not a rule id")
    return PermissionChoices(**values)


def choices_lines(choices: PermissionChoices) -> list[str]:
    """`[permissions]` lines that `parse_choices` reads back unchanged."""
    pairs = [f"{key} = [{', '.join(quoted(item) for item in getattr(choices, key))}]" for key in KEYS]
    return [f"[{TABLE}]", *pairs]
