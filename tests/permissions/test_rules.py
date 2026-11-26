import pytest

from agents_flow.permissions.rules import (
    Category,
    Effect,
    PermissionRule,
    RulesError,
    parse_rules,
    read_rules,
)
from tests.hooks.conftest import RULES_FIXTURE

RULE = {"category": "push", "effect": "ask", "reason": "Ask.", "commands": ["git push"]}


def test_reads_the_fixture_in_file_order():
    rules = read_rules(RULES_FIXTURE)
    assert rules[0] == PermissionRule(
        Category.PUSH, Effect.ASK, "Push needs the user.", commands=("git push",)
    )
    assert rules[-1].effect is Effect.DENY
    assert rules[-1].codex_prefixes == (("git", "push", ("--force", "-f")),)


def test_missing_file_is_a_rules_error(tmp_path):
    with pytest.raises(RulesError, match=r"rules\.toml"):
        read_rules(tmp_path / "rules.toml")


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ({"format_version": 2, "rule": []}, "format_version must be 1"),
        ({"format_version": 1, "extra": 1}, "unknown top-level keys: extra"),
        ({"format_version": 1, "rule": {}}, "array of tables"),
        ({"format_version": 1, "rule": [RULE | {"color": "red"}]}, "unknown keys color"),
        (
            {"format_version": 1, "rule": [{"category": "push", "effect": "ask", "reason": "x"}]},
            "pattern key",
        ),
        ({"format_version": 1, "rule": [RULE | {"category": "build"}]}, "'build' is not one of"),
        ({"format_version": 1, "rule": [RULE | {"reason": ""}]}, "reason must be"),
        ({"format_version": 1, "rule": [RULE | {"commands": ["x", 1]}]}, "commands must be"),
        ({"format_version": 1, "rule": [RULE | {"codex_prefixes": [[]]}]}, "non-empty list"),
        ({"format_version": 1, "rule": [RULE | {"codex_prefixes": [["git", 3]]}]}, "codex word"),
        ({"format_version": 1, "rule": [RULE | {"codex_prefixes": "git"}]}, "list of patterns"),
        ({"format_version": 1, "rule": ["x"]}, "must be a table"),
    ],
)
def test_bad_rules_are_rejected(data, message):
    with pytest.raises(RulesError, match=message):
        parse_rules(data)


def test_empty_rule_list_is_valid():
    assert parse_rules({"format_version": 1}) == ()
