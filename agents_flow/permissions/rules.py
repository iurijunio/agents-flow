"""Native permission rules (`rules.toml`): the validated form, its reader and the format version.

Contract: "Permission rules format" in docs/design.md. Only format 3 is read. The installer renders
the whole set into each tool's config; the hooks read the D2 rules and the secrets from the
vendored copy.
"""

import tomllib
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path, PurePosixPath

from agents_flow.formats.rule_id import RULE_ID
from agents_flow.permissions.fields import RulesError, check_table, choice, required_text, string_list
from agents_flow.permissions.tables import (
    Sandbox,
    Secrets,
    parse_safe_commands,
    parse_sandbox,
    parse_secrets,
)

FORMAT_VERSION = 3
KIT_RULES = PurePosixPath("permissions", "rules.toml")
RULES_SOURCE = PurePosixPath("kit") / KIT_RULES
TOP_KEYS = frozenset({"format_version", "rule", "secrets", "safe_commands", "sandbox"})
TEXT_KEYS = ("id", "category", "effect", "reason")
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
    COMMIT = "commit"


class Effect(StrEnum):
    """What the tool does on a match."""

    ASK = "ask"
    DENY = "deny"


@dataclass(frozen=True)
class PermissionRule:
    """One `[[rule]]`. `commands` are prefixes of words split by one space.

    `id` is required in the file; its default only keeps rules built in code short.
    """

    category: Category
    effect: Effect
    reason: str
    commands: tuple[str, ...] = ()
    shell_globs: tuple[str, ...] = ()
    codex_prefixes: tuple[tuple[CodexWord, ...], ...] = ()
    claude_paths: tuple[str, ...] = ()
    opencode_paths: tuple[str, ...] = ()
    id: str = ""


@dataclass(frozen=True)
class PermissionSet:
    """The whole file: D2 rules in file order, secrets, safe command prefixes and the sandbox."""

    rules: tuple[PermissionRule, ...]
    sandbox: Sandbox
    secrets: Secrets = field(default_factory=Secrets)
    safe_commands: tuple[str, ...] = ()


def read_permissions(path: Path) -> PermissionSet:
    """Load and validate a rules file. Raise RulesError on a bad or missing file."""
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise RulesError(f"{path}: {error}") from error
    return parse_permissions(data)


def read_rules(path: Path) -> tuple[PermissionRule, ...]:
    """Only the D2 rules of a rules file (what the decision gate needs)."""
    return read_permissions(path).rules


def parse_permissions(data: dict) -> PermissionSet:
    """Validate parsed TOML: known keys, supported version, valid rules and tables."""
    check_table("rules.toml", data, TOP_KEYS)
    if data.get("format_version") != FORMAT_VERSION:
        raise RulesError(f"format_version must be {FORMAT_VERSION}")
    if "sandbox" not in data:
        raise RulesError("[sandbox] is required")
    rules = data.get("rule", [])
    if not isinstance(rules, list):
        raise RulesError("rule must be an array of tables")
    parsed = tuple(parse_rule(f"rule {index}", rule) for index, rule in enumerate(rules, start=1))
    check_unique_ids(parsed)
    return PermissionSet(
        rules=parsed,
        sandbox=parse_sandbox(data["sandbox"]),
        secrets=parse_secrets(data.get("secrets", {})),
        safe_commands=parse_safe_commands(data.get("safe_commands", {})),
    )


def parse_rule(where: str, rule: object) -> PermissionRule:
    """Validate one `[[rule]]` table; `where` names it in errors."""
    table = check_table(where, rule, RULE_KEYS)
    if not any(key in table for key in PATTERN_KEYS):
        raise RulesError(f"{where}: needs at least one pattern key")
    texts = {key: required_text(where, table, key) for key in TEXT_KEYS}
    lists = {key: string_list(where, key, table[key]) for key in LIST_KEYS if key in table}
    if not RULE_ID.fullmatch(texts["id"]):
        raise RulesError(f"{where}: id '{texts['id']}' must use only a-z, 0-9 and '-'")
    return PermissionRule(
        id=texts["id"],
        category=choice(where, Category, texts["category"]),
        effect=choice(where, Effect, texts["effect"]),
        reason=texts["reason"],
        codex_prefixes=codex_prefixes(where, table.get("codex_prefixes", [])),
        **lists,
    )


def check_unique_ids(rules: tuple[PermissionRule, ...]) -> None:
    """Reject a rule id used twice."""
    seen: set[str] = set()
    for rule in rules:
        if rule.id in seen:
            raise RulesError(f"rule id '{rule.id}' is used twice")
        seen.add(rule.id)


def rule_ids(permissions: PermissionSet) -> frozenset[str]:
    """Every rule id of the set."""
    return frozenset(rule.id for rule in permissions.rules)


def codex_prefixes(where: str, value: object) -> tuple[tuple[CodexWord, ...], ...]:
    """Codex patterns: each is a non-empty list of words or of word alternatives."""
    if not isinstance(value, list):
        raise RulesError(f"{where}: codex_prefixes must be a list of patterns")
    return tuple(codex_pattern(where, pattern) for pattern in value)


def codex_pattern(where: str, pattern: object) -> tuple[CodexWord, ...]:
    """One Codex pattern; an inner list holds alternatives for one word."""
    if not isinstance(pattern, list) or not pattern:
        raise RulesError(f"{where}: a codex pattern must be a non-empty list")
    words: list[CodexWord] = []
    for word in pattern:
        if isinstance(word, str) and word:
            words.append(word)
        elif isinstance(word, list) and word:
            words.append(string_list(where, "codex_prefixes", word))
        else:
            raise RulesError(f"{where}: a codex word must be a string or a list of strings")
    return tuple(words)
