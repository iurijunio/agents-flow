import tomllib

import pytest

from agents_flow.install.tool_config.codex_config import BEGIN, CONFIG_FILE, config_file
from agents_flow.install.tool_config.json_files import ConfigFileError
from agents_flow.permissions.tables import Sandbox, SandboxMode
from tests.install.tool_config.rules_data import SANDBOX

KIT_KEYS = {
    "sandbox_mode": "workspace-write",
    "approval_policy": "on-request",
    "sandbox_workspace_write": {"network_access": False},
}


def write_project(tmp_path, text: str) -> None:
    (tmp_path / ".codex").mkdir(exist_ok=True)
    (tmp_path / CONFIG_FILE).write_text(text, encoding="utf-8")


def test_new_config_has_the_sandbox_keys(tmp_path):
    file = config_file(tmp_path, SANDBOX)
    assert file.path == CONFIG_FILE
    assert file.content.startswith(BEGIN + "\n")
    assert tomllib.loads(file.content) == KIT_KEYS


def test_network_true_turns_network_access_on(tmp_path):
    text = config_file(tmp_path, Sandbox(SandboxMode.WORKSPACE, network=True)).content
    assert tomllib.loads(text)["sandbox_workspace_write"] == {"network_access": True}


def test_project_tables_stay_after_the_block_and_reinstall_is_stable(tmp_path):
    write_project(tmp_path, 'model = "o4"\n\n[mcp_servers.docs]\ncommand = "docs"\n')
    first = config_file(tmp_path, SANDBOX).content
    assert tomllib.loads(first) == KIT_KEYS | {"model": "o4", "mcp_servers": {"docs": {"command": "docs"}}}
    write_project(tmp_path, first)
    assert config_file(tmp_path, SANDBOX).content == first


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ('approval_policy = "never"\n', "remove approval_policy"),
        ("[sandbox_workspace_write]\nwritable_roots = []\n", "remove sandbox_workspace_write"),
        ("model = \n", "config.toml"),
        (f"{BEGIN}\nsandbox_mode = 1\n", "no end marker"),
    ],
)
def test_conflicts_and_bad_files_are_errors(tmp_path, text, message):
    write_project(tmp_path, text)
    with pytest.raises(ConfigFileError, match=message):
        config_file(tmp_path, SANDBOX)


def test_a_file_that_is_not_utf8_is_an_error(tmp_path):
    (tmp_path / ".codex").mkdir()
    (tmp_path / CONFIG_FILE).write_bytes(b'model = "\xff"\n')
    with pytest.raises(ConfigFileError, match=r"config.toml"):
        config_file(tmp_path, SANDBOX)
