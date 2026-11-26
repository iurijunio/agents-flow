import json

from agents_flow.install.tool_config.claude import EVENTS, SETTINGS, files, hook_command, permission_lists
from agents_flow.install.tool_config.json_files import command_group
from tests.install.tool_config.rules_data import RULES

COMMAND = 'python "$CLAUDE_PROJECT_DIR/.agents-flow/hooks/run.py" claude'


def settings(tmp_path, existing=None):
    if existing is not None:
        (tmp_path / ".claude").mkdir(exist_ok=True)
        (tmp_path / SETTINGS).write_text(json.dumps(existing), encoding="utf-8")
    (file,) = files(tmp_path, RULES, "python")
    assert file.path == SETTINGS
    return json.loads(file.content)


def test_permission_patterns_per_effect():
    lists = permission_lists(RULES)
    assert lists["ask"] == ["Bash(git push *)", "PowerShell(git push *)", "Edit(**/migrations/**)"]
    assert lists["deny"] == ["Bash(git push *--force*)", "PowerShell(git push *--force*)"]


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
    assert result["permissions"]["allow"] == ["Read"]
    assert result["permissions"]["ask"][0] == "Bash(make *)"


def test_second_install_gives_the_same_file(tmp_path):
    first = settings(tmp_path, {})
    assert settings(tmp_path, first) == first
