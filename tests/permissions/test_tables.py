import pytest

from agents_flow.permissions.fields import RulesError
from agents_flow.permissions.tables import (
    Sandbox,
    SandboxMode,
    Secrets,
    parse_safe_commands,
    parse_sandbox,
    parse_secrets,
)


def test_secrets_read_paths_and_exceptions():
    assert parse_secrets({"paths": [".env"], "except": [".env.example"]}) == Secrets(
        (".env",), (".env.example",)
    )
    assert parse_secrets({}) == Secrets()


def test_safe_commands_read_prefixes():
    assert parse_safe_commands({"commands": ["git status"]}) == ("git status",)


def test_sandbox_reads_mode_and_network():
    assert parse_sandbox({"mode": "workspace", "network": True}) == Sandbox(SandboxMode.WORKSPACE, True)


@pytest.mark.parametrize(
    ("parse", "value", "message"),
    [
        (parse_secrets, {"paths": [".env"], "allow": []}, r"\[secrets\]: unknown keys allow"),
        (parse_secrets, {"except": [""]}, "except must be a list of non-empty strings"),
        (parse_secrets, [], r"\[secrets\]: must be a table"),
        (parse_safe_commands, {"commands": "git status"}, "commands must be a list"),
        (parse_safe_commands, {"command": []}, "unknown keys command"),
        (parse_sandbox, {"mode": "full", "network": False}, "'full' is not one of workspace"),
        (parse_sandbox, {"mode": "workspace"}, "network must be true or false"),
        (parse_sandbox, {"network": False}, "mode must be a non-empty string"),
    ],
)
def test_bad_tables_are_rejected(parse, value, message):
    with pytest.raises(RulesError, match=message):
        parse(value)
