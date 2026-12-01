"""`[quality]` of the project config: read, validated and written back as TOML lines."""

from dataclasses import fields

from agents_flow.config.model import ConfigError, QualityConfig
from agents_flow.formats.basic_strings import quoted
from agents_flow.formats.quality_rules import RULE_IDS

TABLE = "quality"
ENGLISH_KEY = "english"
BOOL_KEYS = ("enabled", "before_write", ENGLISH_KEY)
INT_KEYS = ("file_lines", "function_lines", "test_function_lines", "params")
OFF_KEY = "off"
KEYS = (*BOOL_KEYS, *INT_KEYS, OFF_KEY)


def key_error(key: str, message: str) -> ConfigError:
    """An error about one `[quality]` key, keyed for its line."""
    return ConfigError(f"[{TABLE}] {key} {message}", f"{TABLE}.{key}")


def boolean(key: str, value: object) -> bool:
    """The value if it is a TOML boolean."""
    if not isinstance(value, bool):
        raise key_error(key, "must be true or false")
    return value


def limit(key: str, value: object) -> int:
    """The value if it is an integer above zero."""
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise key_error(key, "must be a positive integer")
    return value


def rule_ids(value: object) -> tuple[str, ...]:
    """The value if it is a list of quality rule ids that may be turned off."""
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise key_error(OFF_KEY, "must be a list of rule ids")
    for item in value:
        if item not in RULE_IDS:
            raise key_error(OFF_KEY, f"'{item}' is not a rule that can be turned off: {', '.join(RULE_IDS)}")
    return tuple(value)


def parse_quality(value: object) -> QualityConfig:
    """Validate the `[quality]` table: known keys and the type of each value."""
    if not isinstance(value, dict):
        raise ConfigError(f"[{TABLE}] must be a table", TABLE)
    unknown = sorted(set(value) - set(KEYS))
    if unknown:
        raise ConfigError(f"[{TABLE}]: unknown keys {', '.join(unknown)}", f"{TABLE}.{unknown[0]}")
    values: dict[str, object] = {key: boolean(key, value[key]) for key in BOOL_KEYS if key in value}
    values.update({key: limit(key, value[key]) for key in INT_KEYS if key in value})
    if OFF_KEY in value:
        values[OFF_KEY] = rule_ids(value[OFF_KEY])
    return QualityConfig(**values)


def toml_value(value: object) -> str:
    """One `[quality]` value as TOML."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, tuple):
        return "[" + ", ".join(quoted(item) for item in value) + "]"
    return str(value)


def quality_lines(quality: QualityConfig) -> list[str]:
    """`[quality]` lines that `parse_quality` reads back unchanged."""
    pairs = [f"{item.name} = {toml_value(getattr(quality, item.name))}" for item in fields(quality)]
    return [f"[{TABLE}]", *pairs]
