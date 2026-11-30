import json

from agents_flow.install.merge.prior import PriorState
from agents_flow.install.tool_config.claude import (
    EVENTS,
    SETTINGS,
    files,
    hook_command,
    merge,
    permission_lists,
)
from agents_flow.install.tool_config.json_files import command_group
from agents_flow.install.tool_config.request import ConfigRequest
from tests.install.tool_config.rules_data import PERMISSIONS, RULES_ONLY

COMMAND = 'python "$CLAUDE_PROJECT_DIR/.agents-flow/runtime/run.py" claude'


def settings(tmp_path, existing=None):
    if existing is not None:
        (tmp_path / ".claude").mkdir(exist_ok=True)
        (tmp_path / SETTINGS).write_text(json.dumps(existing), encoding="utf-8", newline="")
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


def write_settings(tmp_path, text):
    (tmp_path / ".claude").mkdir(exist_ok=True)
    (tmp_path / SETTINGS).write_bytes(text.encode("utf-8"))


def merged(tmp_path, python="python", prior=None, uninstall=False):
    priors = {str(SETTINGS): prior} if prior else {}
    (result,) = merge(ConfigRequest(tmp_path, PERMISSIONS, python, priors, uninstall)).merges
    return result


def test_second_install_changes_nothing(tmp_path):
    first = merged(tmp_path)
    write_settings(tmp_path, first.after)
    assert merged(tmp_path, prior=PriorState(first.entries, created=True)).after == first.after
    assert files(tmp_path, PERMISSIONS, "python") == []


def test_config_conflict_keeps_the_project_value(tmp_path):
    write_settings(tmp_path, json.dumps({"sandbox": {"enabled": False}}))
    result = merged(tmp_path)
    assert json.loads(result.after)["sandbox"]["enabled"] is False
    assert [(c.pointer, c.user_value, c.kit_value) for c in result.conflicts] == [
        ("/sandbox/enabled", False, True)
    ]
    assert "/sandbox/enabled" not in [entry.pointer for entry in result.entries]
    chosen = merged(tmp_path, prior=PriorState(choices={"/sandbox/enabled": "kit"}))
    assert json.loads(chosen.after)["sandbox"]["enabled"] is True


def test_format_kept_with_four_spaces_and_crlf(tmp_path):
    before = '{\r\n    "model": "opus",\r\n    "env": {\r\n        "A": "1"\r\n    }\r\n}\r\n'
    write_settings(tmp_path, before)
    after = merged(tmp_path).after
    assert after.startswith('{\r\n    "model": "opus",\r\n    "env": {\r\n        "A": "1"\r\n    },\r\n')
    assert '\r\n    "permissions": {\r\n        "allow": [\r\n            "Bash(git status *)",' in after
    assert "\n" not in after.replace("\r\n", "")
    assert after.endswith("}\r\n")
    assert not after.startswith("﻿")


def test_owned_hook_entry_is_replaced_and_project_hooks_stay(tmp_path):
    own = {"matcher": "Bash", "hooks": [{"type": "command", "command": "lint.sh"}]}
    write_settings(tmp_path, json.dumps({"hooks": {"Stop": [own]}}))
    first = merged(tmp_path, python="python3.11")
    write_settings(tmp_path, first.after)
    updated = merged(tmp_path, python="python3.13", prior=PriorState(first.entries))
    stop = json.loads(updated.after)["hooks"]["Stop"]
    assert stop == [own, command_group(hook_command("python3.13"))]
    write_settings(tmp_path, updated.after)
    removed = merged(tmp_path, prior=PriorState(updated.entries), uninstall=True)
    assert json.loads(removed.after) == {"hooks": {"Stop": [own]}}
