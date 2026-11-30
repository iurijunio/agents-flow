import tomllib

import pytest

from agents_flow.install.merge.prior import PriorState
from agents_flow.install.merge.result import MergeError
from agents_flow.install.tool_config.codex_config import BEGIN, CONFIG_FILE, config_merge
from agents_flow.install.tool_config.request import ConfigRequest
from agents_flow.install.writer import ProjectFileError
from agents_flow.permissions.rules import PermissionSet
from agents_flow.permissions.tables import Sandbox, SandboxMode
from tests.install.tool_config.rules_data import RULES_ONLY

KIT_KEYS = {
    "sandbox_mode": "workspace-write",
    "approval_policy": "on-request",
    "sandbox_workspace_write": {"network_access": False},
}


def write_project(tmp_path, text: str) -> None:
    (tmp_path / ".codex").mkdir(exist_ok=True)
    (tmp_path / CONFIG_FILE).write_text(text, encoding="utf-8", newline="")


def merged(tmp_path, permissions=RULES_ONLY, prior=None):
    priors = {str(CONFIG_FILE): prior} if prior else {}
    return config_merge(ConfigRequest(tmp_path, permissions, "python", priors))


def test_new_config_has_the_sandbox_keys(tmp_path):
    result = merged(tmp_path)
    assert result.path == str(CONFIG_FILE)
    assert result.after.startswith(BEGIN + "\n")
    assert tomllib.loads(result.after) == KIT_KEYS
    assert result.created


def test_network_true_turns_network_access_on(tmp_path):
    permissions = PermissionSet(RULES_ONLY.rules, Sandbox(SandboxMode.WORKSPACE, network=True))
    assert tomllib.loads(merged(tmp_path, permissions).after)["sandbox_workspace_write"] == {
        "network_access": True
    }


def test_project_tables_stay_after_the_block_and_reinstall_is_stable(tmp_path):
    write_project(tmp_path, 'model = "o4"\n\n[mcp_servers.docs]\ncommand = "docs"\n')
    first = merged(tmp_path)
    assert tomllib.loads(first.after) == KIT_KEYS | {
        "model": "o4",
        "mcp_servers": {"docs": {"command": "docs"}},
    }
    write_project(tmp_path, first.after)
    assert merged(tmp_path, prior=PriorState(first.entries)).after == first.after


def test_a_declared_workspace_table_takes_the_network_key(tmp_path):
    write_project(tmp_path, "[sandbox_workspace_write]\nwritable_roots = []\n")
    result = merged(tmp_path)
    assert tomllib.loads(result.after)["sandbox_workspace_write"] == {
        "network_access": False,
        "writable_roots": [],
    }


def test_a_project_value_is_a_conflict(tmp_path):
    write_project(tmp_path, 'approval_policy = "never"\n')
    result = merged(tmp_path)
    assert tomllib.loads(result.after)["approval_policy"] == "never"
    assert [conflict.pointer for conflict in result.conflicts] == ["/approval_policy"]


@pytest.mark.parametrize(
    ("text", "message"), [("model = \n", "config.toml"), (f"{BEGIN}\nx = 1\n", "expected one")]
)
def test_bad_files_are_errors(tmp_path, text, message):
    write_project(tmp_path, text)
    with pytest.raises(MergeError, match=message):
        merged(tmp_path)


def test_a_file_that_is_not_utf8_is_an_error(tmp_path):
    (tmp_path / ".codex").mkdir()
    (tmp_path / CONFIG_FILE).write_bytes(b'model = "\xff"\n')
    with pytest.raises(ProjectFileError, match=r"config.toml"):
        merged(tmp_path)
