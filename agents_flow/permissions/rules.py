"""Native permission rules (`rules.toml`): the validated form, its reader and the format version.

Contract: "Permission rules format" in docs/design.md. The installer renders the rules into each
tool's config; the decision-gate hook reads the D2 command prefixes from the vendored copy.
"""

import tomllib
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path, PurePosixPath

FORMAT_VERSION = 1
KIT_RULES = PurePosixPath("permissions", "rules.toml")
RULES_SOURCE = PurePosixPath("kit") / KIT_RULES
TOP_KEYS = frozenset({"format_version", "rule"})
TEXT_KEYS = ("category", "effect", "reason")
LIST_KEYS = ("commands", "shell_globs", "claude_paths", "opencode_paths")
PATTERN_KEYS = (*LIST_KEYS, "codex_prefixes")
RULE_KEYS = frozenset({*TEXT_KEYS, *PATTERN_KEYS})
CodexWord = str | tuple[str, ...]


class Category(StrEnum):
    """What the rule guards (D2)."""

    PUSH = "push"
    BRANCH = "branch"
    DEPENDENCY = "dependency"
    DELETE = "delete"
    MIGRATION = "migration"


class Effect(StrEnum):
    """What the tool does on a match."""

    ASK = "ask"
    DENY = "deny"


class RulesError(ValueError):
    """The rules file breaks the format."""


@dataclass(frozen=True)
class PermissionRule:
    """One `[[rule]]`. `commands` are prefixes of words split by one space."""

    category: Category
    effect: Effect
    reason: str
    commands: tuple[str, ...] = ()
    shell_globs: tuple[str, ...] = ()
    codex_prefixes: tuple[tuple[CodexWord, ...], ...] = ()
    claude_paths: tuple[str, ...] = ()
    opencode_paths: tuple[str, ...] = ()


def read_rules(path: Path) -> tuple[PermissionRule, ...]:
    """Load and validate a rules file. Raise RulesError on a bad or missing file."""
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise RulesError(f"{path}: {error}") from error
    return parse_rules(data)


def parse_rules(data: dict) -> tuple[PermissionRule, ...]:
    """Validate parsed TOML: known keys, supported version, valid rules."""
    unknown = sorted(set(data) - TOP_KEYS)
    if unknown:
        raise RulesError(f"unknown top-level keys: {', '.join(unknown)}")
    if data.get("format_version") != FORMAT_VERSION:
        raise RulesError(f"format_version must be {FORMAT_VERSION}")
    rules = data.get("rule", [])
    if not isinstance(rules, list):
        raise RulesError("rule must be an array of tables")
    return tuple(parse_rule(index, rule) for index, rule in enumerate(rules, start=1))


def parse_rule(index: int, rule: object) -> PermissionRule:
    """Validate one `[[rule]]` table; `index` names it in errors."""
    if not isinstance(rule, dict):
        raise RulesError(f"rule {index}: must be a table")
    unknown = sorted(set(rule) - RULE_KEYS)
    if unknown:
        raise RulesError(f"rule {index}: unknown keys {', '.join(unknown)}")
    if not any(key in rule for key in PATTERN_KEYS):
        raise RulesError(f"rule {index}: needs at least one pattern key")
    texts = {key: required_text(index, rule, key) for key in TEXT_KEYS}
    lists = {key: string_list(index, key, rule[key]) for key in LIST_KEYS if key in rule}
    return PermissionRule(
        category=choice(index, Category, texts["category"]),
        effect=choice(index, Effect, texts["effect"]),
        reason=texts["reason"],
        codex_prefixes=codex_prefixes(index, rule.get("codex_prefixes", [])),
        **lists,
    )


def required_text(index: int, rule: dict, key: str) -> str:
    """A required non-empty string field."""
    value = rule.get(key)
    if not isinstance(value, str) or not value:
        raise RulesError(f"rule {index}: {key} must be a non-empty string")
    return value


def choice[E: StrEnum](index: int, enum: type[E], value: str) -> E:
    """The enum member named by `value`."""
    try:
        return enum(value)
    except ValueError:
        options = ", ".join(member.value for member in enum)
        raise RulesError(f"rule {index}: '{value}' is not one of {options}") from None


def string_list(index: int, key: str, value: object) -> tuple[str, ...]:
    """A list of non-empty strings."""
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise RulesError(f"rule {index}: {key} must be a list of non-empty strings")
    return tuple(value)


def codex_prefixes(index: int, value: object) -> tuple[tuple[CodexWord, ...], ...]:
    """Codex patterns: each is a non-empty list of words or of word alternatives."""
    if not isinstance(value, list):
        raise RulesError(f"rule {index}: codex_prefixes must be a list of patterns")
    return tuple(codex_pattern(index, pattern) for pattern in value)


def codex_pattern(index: int, pattern: object) -> tuple[CodexWord, ...]:
    """One Codex pattern; an inner list holds alternatives for one word."""
    if not isinstance(pattern, list) or not pattern:
        raise RulesError(f"rule {index}: a codex pattern must be a non-empty list")
    words: list[CodexWord] = []
    for word in pattern:
        if isinstance(word, str) and word:
            words.append(word)
        elif isinstance(word, list) and word:
            words.append(string_list(index, "codex_prefixes", word))
        else:
            raise RulesError(f"rule {index}: a codex word must be a string or a list of strings")
    return tuple(words)
