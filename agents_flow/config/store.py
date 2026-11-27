"""Read and write `.agents-flow/config.toml`. A missing file or key means the default."""

import re
import tomllib
from pathlib import Path

from agents_flow.config.model import FORMAT_VERSION, TIER_NAMES, TOOLS, Config, ConfigError, default_tiers
from agents_flow.config.paths import config_path
from agents_flow.formats.basic_strings import checked_key, quoted

INT_KEYS = (
    "session_token_limit",
    "agents_md_line_cap",
    "envelope_char_cap",
    "response_char_cap",
    "filter_line_cap",
    "search_line_cap",
)
LIST_KEYS = ("test_patterns", "contract_paths")
COMMAND_TABLES = {"format": "format_commands", "lint": "lint_commands"}
KNOWN_KEYS = frozenset({"format_version", "tiers", *INT_KEYS, *LIST_KEYS, *COMMAND_TABLES})


def read_config(root: Path) -> Config:
    """Load the config of the project at `root`. Raise ConfigError on a bad file."""
    path = config_path(root)
    if not path.is_file():
        return Config()
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise ConfigError(f"{path}: {error}") from error
    return parse_config(data)


def parse_config(data: dict) -> Config:
    """Validate parsed TOML and fill missing keys with defaults."""
    check_version(data.get("format_version", FORMAT_VERSION))
    unknown = sorted(set(data) - KNOWN_KEYS)
    if unknown:
        raise ConfigError(f"unknown config keys: {', '.join(unknown)}")
    values: dict[str, object] = {}
    for key in INT_KEYS:
        if key in data:
            values[key] = positive_int(key, data[key])
    for key in LIST_KEYS:
        if key in data:
            values[key] = string_list(key, data[key])
    for key, field_name in COMMAND_TABLES.items():
        if key in data:
            values[field_name] = string_table(key, data[key])
    if "tiers" in data:
        values["tiers"] = parse_tiers(data["tiers"])
    check_patterns(values.get("test_patterns", ()))
    return Config(**values)


def check_version(version: object) -> None:
    """Reject a format version this code does not know."""
    if version != FORMAT_VERSION:
        raise ConfigError(f"format_version {version!r} is not supported (expected {FORMAT_VERSION})")


def positive_int(key: str, value: object) -> int:
    """Return the value if it is an integer above zero."""
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ConfigError(f"{key} must be a positive integer")
    return value


def string_list(key: str, value: object) -> tuple[str, ...]:
    """Return the value as a tuple if it is a list of strings."""
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ConfigError(f"{key} must be a list of strings")
    return tuple(value)


def string_table(key: str, value: object) -> dict[str, str]:
    """Return the value if it is a table of string values."""
    if not isinstance(value, dict) or not all(isinstance(item, str) for item in value.values()):
        raise ConfigError(f"[{key}] must map names to strings")
    return dict(value)


def parse_tiers(value: object) -> dict[str, dict[str, str]]:
    """Merge `[tiers.<tool>]` tables over the defaults, key by key."""
    if not isinstance(value, dict):
        raise ConfigError("[tiers] must hold one table per tool")
    tiers = default_tiers()
    for tool, models in value.items():
        if tool not in TOOLS:
            raise ConfigError(f"[tiers.{tool}]: unknown tool; choose from {', '.join(TOOLS)}")
        table = string_table(f"tiers.{tool}", models)
        unknown = sorted(set(table) - set(TIER_NAMES))
        if unknown:
            raise ConfigError(f"[tiers.{tool}]: unknown tiers {', '.join(unknown)}")
        tiers[tool].update(table)
    return tiers


def check_patterns(patterns: tuple[str, ...]) -> None:
    """Reject a test pattern that is not a valid regular expression."""
    for pattern in patterns:
        try:
            re.compile(pattern)
        except re.error as error:
            raise ConfigError(f"test_patterns: '{pattern}' is not a valid regex: {error}") from error


def config_text(config: Config) -> str:
    """Write the config as TOML that `parse_config` reads back unchanged."""
    lines = [
        f"format_version = {FORMAT_VERSION}",
        *(f"{key} = {getattr(config, key)}" for key in INT_KEYS),
        *(f"{key} = {toml_list(getattr(config, key))}" for key in LIST_KEYS),
    ]
    for tool, models in config.tiers.items():
        lines.extend(["", f"[tiers.{checked_key(tool)}]", *toml_pairs(models)])
    for key, field_name in COMMAND_TABLES.items():
        lines.extend(["", f"[{key}]", *toml_pairs(getattr(config, field_name))])
    return "\n".join(lines) + "\n"


def toml_list(items: tuple[str, ...]) -> str:
    """Write a one-line TOML array of strings."""
    return "[" + ", ".join(quoted(item) for item in items) + "]"


def toml_pairs(table: dict[str, str]) -> list[str]:
    """Write `key = "value"` lines."""
    return [f"{checked_key(key)} = {quoted(value)}" for key, value in table.items()]


def write_config(root: Path, config: Config) -> Path:
    """Write the config file of the project at `root` with LF line endings."""
    path = config_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(config_text(config), encoding="utf-8", newline="\n")
    return path
