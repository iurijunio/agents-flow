"""Install and update answers and plans: merges, conflicts, found commands, owned entries."""

import json
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from agents_flow.config.model import ConfigError
from agents_flow.install.commands.install_run import run_install
from agents_flow.install.manifest import read_manifest
from tests.install.commands.conftest import Runner, ScriptedPrompter, commit_all

BLOCK_BEGIN = "<!-- agents-flow:begin -->"
PROJECT_HOOK = {"matcher": "Bash", "hooks": [{"type": "command", "command": "echo project"}]}


def hook_commands(settings: dict) -> list[str]:
    """Every hook command in a Claude settings document."""
    return [
        hook["command"]
        for groups in settings.get("hooks", {}).values()
        for group in groups
        for hook in group["hooks"]
    ]


def test_existing_agents_md_gets_block_on_top(runner: Runner, project: Path) -> None:
    assert runner.install("--yes") == 0
    text = (project / "AGENTS.md").read_text(encoding="utf-8")
    assert text.startswith(BLOCK_BEGIN)
    assert text.endswith("# App rules\n- Use tabs.\n")


def test_claude_md_only_moves_on_yes(runner: Runner, project: Path) -> None:
    (project / "AGENTS.md").unlink()
    (project / "CLAUDE.md").write_text("Old rules.\n", encoding="utf-8")
    commit_all(project)
    assert runner.install("--yes", prompter=ScriptedPrompter({"Move it": True})) == 0
    agents = (project / "AGENTS.md").read_text(encoding="utf-8")
    assert agents.startswith(BLOCK_BEGIN) and "Old rules." in agents
    assert (project / "CLAUDE.md").read_text(encoding="utf-8").strip() == "@AGENTS.md"


def test_config_conflict_keeps_user_value(runner: Runner, project: Path) -> None:
    settings = project / ".claude" / "settings.json"
    settings.write_text(json.dumps({"sandbox": {"enabled": False}}), encoding="utf-8")
    commit_all(project)
    assert runner.install("--yes") == 0
    assert json.loads(settings.read_text(encoding="utf-8"))["sandbox"]["enabled"] is False
    assert "conflict kept as yours: .claude/settings.json /sandbox/enabled" in runner.lines
    manifest = read_manifest(project)
    assert manifest is not None
    assert manifest.shared[".claude/settings.json"].choices == {"/sandbox/enabled": "user"}


def test_format_kept(runner: Runner, project: Path) -> None:
    settings = project / ".claude" / "settings.json"
    settings.write_bytes(b'{\r\n    "model": "opus"\r\n}\r\n')
    commit_all(project)
    assert runner.install("--yes") == 0
    text = settings.read_bytes().decode("utf-8")
    assert '\r\n    "model": "opus",\r\n' in text
    assert "\n" not in text.replace("\r\n", "")


def test_found_command_accepted(runner: Runner, project: Path) -> None:
    (project / "Makefile").write_text("test:\n\tpytest -q\n", encoding="utf-8")
    (project / ".agents-flow").mkdir()
    (project / ".agents-flow" / "config.toml").write_text('test_patterns = ["nothing"]\n', encoding="utf-8")
    commit_all(project)
    assert runner.install("--yes", prompter=ScriptedPrompter({"Add test": True})) == 0
    config = (project / ".agents-flow" / "config.toml").read_text(encoding="utf-8")
    assert "make test" in config.replace("\\", "")
    settings = json.loads((project / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert "Bash(make test *)" in settings["permissions"]["allow"]


def test_update_replaces_old_hook_entries_and_keeps_project_ones(runner: Runner, project: Path) -> None:
    settings = project / ".claude" / "settings.json"
    settings.write_text(json.dumps({"hooks": {"PreToolUse": [PROJECT_HOOK]}}), encoding="utf-8")
    commit_all(project)
    old = replace(runner.options("--yes"), python="python")
    run_install(old, ScriptedPrompter(), runner.lines.append, lambda _name: None)
    commit_all(project)
    assert runner.install("--yes") == 0
    commands = hook_commands(json.loads(settings.read_text(encoding="utf-8")))
    assert "echo project" in commands
    assert not any(command.startswith("python ") for command in commands)
    assert any(command.startswith(sys.executable) for command in commands)


def test_edited_kit_file_is_kept_as_conflict(runner: Runner, project: Path) -> None:
    assert runner.install("--yes") == 0
    agent = project / ".claude" / "agents" / "builder.md"
    agent.write_text("my own builder\n", encoding="utf-8")
    commit_all(project)
    assert runner.install("--yes") == 0
    assert agent.read_text(encoding="utf-8") == "my own builder\n"
    assert any(line.startswith("conflict .claude/agents/builder.md") for line in runner.lines)


def test_declined_offer_is_not_asked_again(runner: Runner, project: Path) -> None:
    (project / "Makefile").write_text("test:\n\tpytest -q\n", encoding="utf-8")
    (project / ".agents-flow").mkdir()
    (project / ".agents-flow" / "config.toml").write_text('test_patterns = ["nothing"]\n', encoding="utf-8")
    commit_all(project)
    assert runner.install("--yes") == 0
    manifest = read_manifest(project)
    assert manifest is not None
    assert manifest.install.declined == ("test:make test", "quality:pre-commit:hook", "quality:english:true")
    commit_all(project)
    prompter = ScriptedPrompter()
    assert runner.install("--yes", prompter=prompter) == 0
    assert not any("make test" in question for question in prompter.asked)


def test_model_offer_writes_changed_tiers(runner: Runner, project: Path) -> None:
    prompter = ScriptedPrompter({"Keep the default": False, "claude default": "opus"})
    assert runner.install("--yes", prompter=prompter) == 0
    config = (project / ".agents-flow" / "config.toml").read_text(encoding="utf-8")
    assert '[tiers.claude]\ndefault = "opus"' in config
    builder = (project / ".claude" / "agents" / "builder.md").read_text(encoding="utf-8")
    assert 'model: "opus"' in builder


def test_bad_off_id_stops_with_its_line(runner: Runner, project: Path) -> None:
    (project / ".agents-flow").mkdir()
    (project / ".agents-flow" / "config.toml").write_text('[permissions]\noff = ["nope"]\n', encoding="utf-8")
    with pytest.raises(ConfigError, match="line 2"):
        runner.install("--yes")


def opencode_project(project: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """A project config that repeats a global provider and holds an inline key."""
    folder = tmp_path / "xdg" / "opencode"
    folder.mkdir(parents=True)
    (folder / "opencode.json").write_text(json.dumps({"provider": {"router": {}}}), encoding="utf-8")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    config = project / "opencode.json"
    config.write_text(json.dumps({"provider": {"router": {"options": {"apiKey": "sk-9"}}}}), encoding="utf-8")
    commit_all(project)
    return config


def test_opencode_cleanup_removes_on_yes_and_warns(
    runner: Runner, project: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    config = opencode_project(project, monkeypatch, tmp_path)
    prompter = ScriptedPrompter({"repeats your global OpenCode": True})
    assert runner.install("--yes", prompter=prompter, tools=("opencode",)) == 0
    data = json.loads(config.read_text(encoding="utf-8"))
    assert "provider" not in data
    assert data["default_agent"] == "orchestrator"
    assert any("provider 'router' has an API key" in line for line in runner.lines)


def test_opencode_cleanup_declined_is_kept_and_recorded(
    runner: Runner, project: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    config = opencode_project(project, monkeypatch, tmp_path)
    assert runner.install("--yes", tools=("opencode",)) == 0
    assert "router" in json.loads(config.read_text(encoding="utf-8"))["provider"]
    manifest = read_manifest(project)
    assert manifest is not None
    assert "opencode:cleanup" in manifest.install.declined
