import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from agents_flow.cli import main
from agents_flow.config.paths import state_folder
from agents_flow.install.dev_install import (
    CONFIG_WRITERS,
    STATE_LINE,
    gitignore_files,
    is_inside_source,
    package_folder,
)
from agents_flow.install.vendor import ENTRY_SCRIPT
from agents_flow.render.targets import RENDERERS
from tests.conftest import FIXTURE_KIT
from tests.hooks.conftest import PAYLOADS, RULES_FIXTURE


@pytest.fixture
def kit(tmp_path: Path) -> Path:
    """The fixture kit plus the fixture permission rules."""
    folder = tmp_path / "kit"
    shutil.copytree(FIXTURE_KIT, folder)
    (folder / "permissions").mkdir()
    shutil.copyfile(RULES_FIXTURE, folder / "permissions" / "rules.toml")
    return folder


@pytest.fixture
def target(tmp_path: Path, kit: Path) -> Path:
    """A scratch project after a dev install for every tool."""
    folder = tmp_path / "project"
    folder.mkdir()
    assert (
        main(["--kit", str(kit), "--target", str(folder), "--dev-install", "--python", sys.executable]) == 0
    )
    return folder


def run_hook(target: Path, tool: str, payload: dict) -> str:
    """Pipe one payload through the vendored runner with only the target on the import path."""
    result = subprocess.run(
        [sys.executable, "-E", "-s", str(target / ENTRY_SCRIPT), tool],
        input=json.dumps(payload).encode("utf-8"),
        cwd=target,
        capture_output=True,
        check=True,
        timeout=60,
    )
    return result.stdout.decode("utf-8")


def fixture_payload(tool: str, name: str, target: Path) -> dict:
    payload = json.loads((PAYLOADS / tool / f"{name}.json").read_text(encoding="utf-8"))
    return payload | {"cwd": str(target)}


def test_dev_install_writes_every_tool_config(target: Path):
    for relative in (
        ".claude/settings.json",
        ".codex/hooks.json",
        ".codex/rules/agents-flow.rules",
        "opencode.json",
        ".opencode/plugins/agents-flow/index.ts",
        ".claude/agents/finder.md",
        ".claude/skills/clarify/SKILL.md",
        ".agents/skills/clarify/references/rounds.md",
        "AGENTS.md",
        "CLAUDE.md",
    ):
        assert (target / relative).is_file(), relative
    assert (target / ".gitignore").read_text(encoding="utf-8") == f"{STATE_LINE}\n"


def test_vendored_runner_blocks_tests_in_the_main_agent(target: Path):
    output = json.loads(run_hook(target, "claude", fixture_payload("claude", "pre_tool_bash", target)))
    assert output["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert "verifier" in output["hookSpecificOutput"]["permissionDecisionReason"]


def test_vendored_runner_reads_the_vendored_rules(target: Path):
    payload = fixture_payload("codex", "pre_tool_bash", target)
    payload["tool_input"] = {"command": "git reset --hard HEAD~1"}
    output = json.loads(run_hook(target, "codex", payload))
    assert "branch change or history rewrite" in output["hookSpecificOutput"]["permissionDecisionReason"]


def test_opencode_idle_rejects_once_then_passes(target: Path):
    payload = {"format": 1, "hook": "idle", "sessionID": "s1", "directory": str(target), "agent": "build"}
    subprocess.run(["git", "init", "-q"], cwd=target, check=True, timeout=60)
    (target / "scratch.tmp").write_text("x", encoding="utf-8")
    assert json.loads(run_hook(target, "opencode", payload))["action"] == "block"
    assert run_hook(target, "opencode", payload) == ""
    assert any(state_folder(target).iterdir())


def test_second_dev_install_changes_nothing(target: Path, kit: Path):
    before = {path: path.read_bytes() for path in target.rglob("*") if path.is_file()}
    assert (
        main(["--kit", str(kit), "--target", str(target), "--dev-install", "--python", sys.executable]) == 0
    )
    after = {path: path.read_bytes() for path in target.rglob("*") if path.is_file()}
    assert after == before


def test_dev_install_keeps_existing_instructions(tmp_path: Path, kit: Path, capsys):
    folder = tmp_path / "own"
    folder.mkdir()
    (folder / "CLAUDE.md").write_text("mine\n", encoding="utf-8")
    assert main(["--kit", str(kit), "--target", str(folder), "--dev-install"]) == 0
    assert (folder / "CLAUDE.md").read_text(encoding="utf-8") == "mine\n"
    assert not (folder / "AGENTS.md").exists()
    out = capsys.readouterr().out
    assert out.startswith("Skipped AGENTS.md and CLAUDE.md: the target already has CLAUDE.md\n")


def test_gitignore_line_is_appended_once(tmp_path: Path):
    (tmp_path / ".gitignore").write_text("node_modules/", encoding="utf-8")
    (file,) = gitignore_files(tmp_path)
    assert file.content == f"node_modules/\n{STATE_LINE}\n"
    (tmp_path / ".gitignore").write_text(file.content, encoding="utf-8")
    assert gitignore_files(tmp_path) == []


def test_every_renderer_has_a_config_writer():
    assert set(CONFIG_WRITERS) == set(RENDERERS)


def test_targets_inside_the_source_repository_are_detected(tmp_path: Path):
    assert is_inside_source(package_folder().parent / "scratch")
    assert not is_inside_source(tmp_path)
