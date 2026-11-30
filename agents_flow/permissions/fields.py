"""Field validators shared by the `rules.toml` readers. `where` names the table in errors."""

from enum import StrEnum
from typing import TypeVar

E = TypeVar("E", bound=StrEnum)


class RulesError(ValueError):
    """The rules file breaks the format."""


def check_table(where: str, value: object, allowed: frozenset[str]) -> dict:
    """The value as a table whose keys are all in `allowed`."""
    if not isinstance(value, dict):
        raise RulesError(f"{where}: must be a table")
    unknown = sorted(set(value) - allowed)
    if unknown:
        raise RulesError(f"{where}: unknown keys {', '.join(unknown)}")
    return value


def required_text(where: str, table: dict, key: str) -> str:
    """A required non-empty string field."""
    value = table.get(key)
    if not isinstance(value, str) or not value:
        raise RulesError(f"{where}: {key} must be a non-empty string")
    return value


def required_bool(where: str, table: dict, key: str) -> bool:
    """A required boolean field."""
    value = table.get(key)
    if not isinstance(value, bool):
        raise RulesError(f"{where}: {key} must be true or false")
    return value


def choice(where: str, enum: type[E], value: str) -> E:
    """The enum member named by `value`."""
    try:
        return enum(value)
    except ValueError:
        options = ", ".join(member.value for member in enum)
        raise RulesError(f"{where}: '{value}' is not one of {options}") from None


def string_list(where: str, key: str, value: object) -> tuple[str, ...]:
    """A list of non-empty strings."""
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise RulesError(f"{where}: {key} must be a list of non-empty strings")
    return tuple(value)
