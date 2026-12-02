"""Read and write `.agents-flow/config.toml`. A missing file or key means the default."""

import re
import tomllib
from pathlib import Path

from agents_flow.config.key_lines import located
from agents_flow.config.model import FORMAT_VERSION, TIER_NAMES, TOOLS, Config, ConfigError, default_tiers
from agents_flow.config.paths import CONFIG_FILE, config_path
from agents_flow.config.permission_choices import TABLE as PERMISSIONS_TABLE
from agents_flow.config.permission_choices import choices_lines, parse_choices
from agents_flow.config.quality_choices import TABLE as QUALITY_TABLE
from agents_flow.config.quality_choices import parse_quality, quality_lines
from agents_flow.formats.basic_strings import BOM, checked_key, quoted

INT_KEYS = (
    "session_token_limit",
    "agents_md_line_cap",
    "envelope_char_cap",
    "response_char_cap",
    "filter_line_cap",
    "search_line_cap",
)
LIST_KEYS = ("test_patterns", "contract_paths")
COMMAND_TABLES = {"format": "format_commands", "lint": "lint_commands", "lint_stdin": "lint_stdin_commands"}
KNOWN_KEYS = frozenset(
    {"format_version", "tiers", PERMISSIONS_TABLE, QUALITY_TABLE, *INT_KEYS, *LIST_KEYS, *COMMAND_TABLES}
)


def read_config(root: Path) -> Config:
    """Load the config of the project at `root`. Raise ConfigError, with the line of a bad key."""
    return read_config_text(root)[1]


def read_config_text(root: Path) -> tuple[str | None, Config]:
    """The config text exactly as stored (None when absent) and its parsed form. Raise ConfigError."""
    path = config_path(root)
    if not path.is_file():
        return None, Config()
    try:
        text = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise ConfigError(f"{path}: {error}") from error
    return text, parse_config_text(text, str(path))


def parse_config_text(text: str, label: str = CONFIG_FILE) -> Config:
    """Parse config text (a BOM is allowed). Raise ConfigError, with the line of a bad key."""
    try:
        data = tomllib.loads(text.removeprefix(BOM))
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"{label}: {error}") from error
    try:
        return parse_config(data)
    except ConfigError as error:
        raise located(error, text.removeprefix(BOM)) from error


def locate_error(root: Path, error: ConfigError) -> ConfigError:
    """The error with the line of its key in the project's config file, when the file has it."""
    path = config_path(root)
    try:
        text = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):  # swallow: no readable file, so no line to add
        return error
    return located(error, text.removeprefix(BOM))


def parse_config(data: dict) -> Config:
    """Validate parsed TOML and fill missing keys with defaults."""
    check_version(data.get("format_version", FORMAT_VERSION))
    unknown = sorted(set(data) - KNOWN_KEYS)
    if unknown:
        raise ConfigError(f"unknown config keys: {', '.join(unknown)}", unknown[0])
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
    if PERMISSIONS_TABLE in data:
        values["permissions"] = parse_choices(data[PERMISSIONS_TABLE])
    if QUALITY_TABLE in data:
        values["quality"] = parse_quality(data[QUALITY_TABLE])
    check_patterns(values.get("test_patterns", ()))
    return Config(**values)


def check_version(version: object) -> None:
    """Reject a format version this code does not know."""
    if version != FORMAT_VERSION:
        raise ConfigError(
            f"format_version {version!r} is not supported (expected {FORMAT_VERSION})", "format_version"
        )


def positive_int(key: str, value: object) -> int:
    """Return the value if it is an integer above zero."""
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ConfigError(f"{key} must be a positive integer", key)
    return value


def string_list(key: str, value: object) -> tuple[str, ...]:
    """Return the value as a tuple if it is a list of strings."""
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ConfigError(f"{key} must be a list of strings", key)
    return tuple(value)


def string_table(key: str, value: object) -> dict[str, str]:
    """Return the value if it is a table of string values."""
    if not isinstance(value, dict) or not all(isinstance(item, str) for item in value.values()):
        raise ConfigError(f"[{key}] must map names to strings", key)
    return dict(value)


def parse_tiers(value: object) -> dict[str, dict[str, str]]:
    """Each `[tiers.<tool>]` table replaces the default table of that tool."""
    if not isinstance(value, dict):
        raise ConfigError("[tiers] must hold one table per tool", "tiers")
    tiers = default_tiers()
    for tool, models in value.items():
        if tool not in TOOLS:
            raise ConfigError(
                f"[tiers.{tool}]: unknown tool; choose from {', '.join(TOOLS)}", f"tiers.{tool}"
            )
        table = string_table(f"tiers.{tool}", models)
        unknown = sorted(set(table) - set(TIER_NAMES))
        if unknown:
            raise ConfigError(
                f"[tiers.{tool}]: unknown tiers {', '.join(unknown)}", f"tiers.{tool}.{unknown[0]}"
            )
        tiers[tool] = table
    return tiers


def check_patterns(patterns: tuple[str, ...]) -> None:
    """Reject a test pattern that is not a valid regular expression."""
    for pattern in patterns:
        try:
            re.compile(pattern)
        except re.error as error:
            message = f"test_patterns: '{pattern}' is not a valid regex: {error}"
            raise ConfigError(message, "test_patterns") from error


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
    lines.extend(["", *choices_lines(config.permissions)])
    lines.extend(["", *quality_lines(config.quality)])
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
