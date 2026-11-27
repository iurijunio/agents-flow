import json

import pytest

from agents_flow.install.tool_config.claude import EVENTS, SETTINGS, files, hook_command, permission_lists
from agents_flow.install.tool_config.json_files import ConfigFileError, command_group
from tests.install.tool_config.rules_data import PERMISSIONS, RULES_ONLY

COMMAND = 'python "$CLAUDE_PROJECT_DIR/.agents-flow/runtime/run.py" claude'


def settings(tmp_path, existing=None):
    if existing is not None:
        (tmp_path / ".claude").mkdir(exist_ok=True)
        (tmp_path / SETTINGS).write_text(json.dumps(existing), encoding="utf-8")
    (file,) = files(tmp_path, PERMISSIONS, "python")
    assert file.path == SETTINGS
    return json.loads(file.content)


def test_permission_patterns_per_effect():
    lists = permission_lists(RULES_ONLY)
    assert set(lists) == {"ask", "deny"}
    assert lists["ask"] == ["Bash(git push *)", "PowerShell(git push *)", "Edit(**/migrations/**)"]
    assert lists["deny"] == ["Bash(git push *--force*)", "PowerShell(git push *--force*)"]


def test_secrets_close_the_deny_list_with_negated_exceptions():
    deny = permission_lists(PERMISSIONS)["deny"]
    assert deny[-4:] == ["Read(./.env)", "Read(./.env.*)", "Read(./**/*.pem)", "Read(!/.env.example)"]
    assert deny[0] == "Bash(git push *--force*)"


def test_safe_commands_are_allowed_in_both_shells():
    assert permission_lists(PERMISSIONS)["allow"] == ["Bash(git status *)", "PowerShell(git status *)"]


def test_sandbox_and_default_mode(tmp_path):
    result = settings(tmp_path, {"sandbox": {"excludedCommands": ["docker"]}})
    assert result["permissions"]["defaultMode"] == "acceptEdits"
    assert result["sandbox"] == {
        "excludedCommands": ["docker"],
        "enabled": True,
        "autoAllowBashIfSandboxed": True,
    }


def test_hooks_cover_the_supported_events(tmp_path):
    hooks = settings(tmp_path)["hooks"]
    assert set(hooks) == set(EVENTS)
    assert {"PreToolUse", "Stop", "SubagentStop"} <= set(EVENTS)
    assert "PostModelRequest" not in EVENTS
    assert hooks["Stop"] == [command_group(COMMAND)]
    assert hook_command("py") == COMMAND.replace("python", "py", 1)


def test_merge_keeps_other_keys_and_rules(tmp_path):
    existing = {"model": "opus", "permissions": {"allow": ["Read"], "ask": ["Bash(make *)"]}}
    result = settings(tmp_path, existing)
    assert result["model"] == "opus"
    assert result["permissions"]["allow"][:2] == ["Read", "Bash(git status *)"]
    assert result["permissions"]["ask"][0] == "Bash(make *)"


def test_second_install_gives_the_same_file(tmp_path):
    first = settings(tmp_path, {})
    assert settings(tmp_path, first) == first


def test_a_different_project_mode_or_sandbox_is_an_error(tmp_path):
    with pytest.raises(ConfigFileError, match=r"permissions.defaultMode is 'plan'"):
        settings(tmp_path, {"permissions": {"defaultMode": "plan"}})
    with pytest.raises(ConfigFileError, match=r"sandbox.enabled is False"):
        settings(tmp_path, {"sandbox": {"enabled": False}})
