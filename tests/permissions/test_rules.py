import pytest

from agents_flow.permissions.rules import (
    Category,
    Effect,
    PermissionRule,
    RulesError,
    parse_permissions,
    read_permissions,
    read_rules,
    rule_ids,
)
from agents_flow.permissions.tables import Sandbox, SandboxMode
from tests.hooks.conftest import RULES_FIXTURE

RULE = {"id": "push", "category": "push", "effect": "ask", "reason": "Ask.", "commands": ["git push"]}
SANDBOX = {"mode": "workspace", "network": False}


def data(*rules: object, **tables: object) -> dict:
    return {"format_version": 3, "sandbox": SANDBOX, "rule": list(rules), **tables}


def test_reads_the_fixture_in_file_order():
    rules = read_rules(RULES_FIXTURE)
    assert rules[0] == PermissionRule(
        Category.PUSH, Effect.ASK, "Push needs the user.", commands=("git push",), id="push"
    )
    assert [rule.id for rule in rules][-3:] == ["schema", "no-verify", "force-push"]
    assert rules[-1].effect is Effect.DENY
    assert rules[-1].codex_prefixes == (("git", "push", ("--force", "-f")),)


def test_reads_the_format_2_tables():
    permissions = read_permissions(RULES_FIXTURE)
    assert permissions.secrets.exceptions == (".env.example",)
    assert ".env.*" in permissions.secrets.paths
    assert permissions.safe_commands[:2] == ("git status", "git diff")
    assert permissions.sandbox == Sandbox(SandboxMode.WORKSPACE, network=False)


def test_missing_file_is_a_rules_error(tmp_path):
    with pytest.raises(RulesError, match=r"rules\.toml"):
        read_rules(tmp_path / "rules.toml")


def test_tables_are_optional_except_the_sandbox():
    permissions = parse_permissions(data())
    assert permissions.rules == ()
    assert permissions.secrets.paths == ()
    assert permissions.safe_commands == ()
    with pytest.raises(RulesError, match=r"\[sandbox\] is required"):
        parse_permissions({"format_version": 3})


@pytest.mark.parametrize(
    ("bad", "message"),
    [
        (data() | {"format_version": 2}, "format_version must be 3"),
        (data() | {"extra": 1}, "rules.toml: unknown keys extra"),
        (data() | {"rule": {}}, "array of tables"),
        (data(RULE | {"color": "red"}), "rule 1: unknown keys color"),
        (data({"id": "a", "category": "push", "effect": "ask", "reason": "x"}), "pattern key"),
        (data(RULE | {"category": "build"}), "'build' is not one of"),
        (data(RULE | {"reason": ""}), "reason must be"),
        (data(RULE | {"commands": ["x", 1]}), "commands must be"),
        (data(RULE | {"codex_prefixes": [[]]}), "non-empty list"),
        (data(RULE | {"codex_prefixes": [["git", 3]]}), "codex word"),
        (data(RULE | {"codex_prefixes": "git"}), "list of patterns"),
        (data("x"), "rule 1: must be a table"),
        (data({k: v for k, v in RULE.items() if k != "id"}), "rule 1: id must be"),
        (data(RULE | {"id": "Push"}), "id 'Push' must use only"),
        (data(RULE, RULE), "rule id 'push' is used twice"),
    ],
)
def test_bad_rules_are_rejected(bad, message):
    with pytest.raises(RulesError, match=message):
        parse_permissions(bad)


def test_rule_ids_lists_every_id():
    assert rule_ids(read_permissions(RULES_FIXTURE)) == {
        "push",
        "branch",
        "dependency",
        "delete",
        "migration",
        "schema",
        "no-verify",
        "force-push",
    }
