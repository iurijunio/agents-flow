"""`run_install`: dry run, dirty files, tool choice, notes, no-op update."""

from pathlib import Path

import pytest

from agents_flow.install.commands.install_run import choose_tools
from agents_flow.install.commands.options import RunOptions, RunStoppedError
from agents_flow.install.manifest import read_manifest
from tests.install.commands.conftest import Runner, ScriptedPrompter, commit_all, git


def tree(folder: Path) -> dict[str, bytes]:
    """Every file under the folder except git data, with its bytes."""
    return {
        path.relative_to(folder).as_posix(): path.read_bytes()
        for path in sorted(folder.rglob("*"))
        if path.is_file() and ".git" not in path.relative_to(folder).parts
    }


def test_dry_run_writes_nothing(runner: Runner, project: Path) -> None:
    before = tree(project)
    assert runner.install("--dry-run") == 0
    assert tree(project) == before
    assert "create   .claude/agents/builder.md [claude]" in runner.lines
    assert any(line.startswith("Plan: ") for line in runner.lines)


def test_dirty_file_stops_and_force_goes_on(runner: Runner, project: Path) -> None:
    (project / "AGENTS.md").write_text("# App rules\n- changed\n", encoding="utf-8")
    with pytest.raises(RunStoppedError, match=r"AGENTS\.md"):
        runner.install("--yes")
    assert not (project / ".agents-flow").exists()
    assert runner.install("--yes", "--force") == 0
    assert read_manifest(project) is not None


def test_tool_detection_keeps_claude_only(kit: Path, project: Path) -> None:
    options = RunOptions(kit, project, None, "python")
    assert choose_tools(options, ScriptedPrompter(), lambda _name: None) == ("claude",)


def test_no_tool_found_stops_on_empty_answer(kit: Path, tmp_path: Path) -> None:
    options = RunOptions(kit, tmp_path, None, "python")
    with pytest.raises(RunStoppedError):
        choose_tools(options, ScriptedPrompter(), lambda _name: None)


def test_yes_accepts_no_command(runner: Runner, project: Path) -> None:
    (project / "Makefile").write_text("test:\n\tpytest -q\n", encoding="utf-8")
    (project / ".agents-flow").mkdir()
    (project / ".agents-flow" / "config.toml").write_text('test_patterns = ["nothing"]\n', encoding="utf-8")
    commit_all(project)
    assert runner.install("--yes") == 0
    assert "make test" not in (project / ".agents-flow" / "config.toml").read_text(encoding="utf-8")
    assert any(line.startswith("offered, not added: test: make test") for line in runner.lines)


def test_rule_off_names_lost_protection(runner: Runner, project: Path) -> None:
    (project / ".agents-flow").mkdir()
    (project / ".agents-flow" / "config.toml").write_text(
        '[permissions]\noff = ["delete"]\n', encoding="utf-8"
    )
    commit_all(project)
    assert runner.install("--yes") == 0
    assert any(line.startswith("rule off, protection lost: delete") for line in runner.lines)
    settings = (project / ".claude" / "settings.json").read_text(encoding="utf-8")
    assert "Bash(rm *)" not in settings


def test_update_after_install_is_a_no_op(runner: Runner, project: Path) -> None:
    assert runner.install("--yes") == 0
    commit_all(project)
    assert runner.install("--yes") == 0
    assert runner.lines[0] == "Plan: nothing to do."
    assert git(project, "status", "--porcelain") == ""


def test_crlf_agents_md_update_is_a_no_op(runner: Runner, project: Path) -> None:
    (project / "AGENTS.md").write_bytes(b"# App rules\r\n- Use tabs.\r\n")
    commit_all(project)
    assert runner.install("--yes") == 0
    text = (project / "AGENTS.md").read_bytes()
    assert b"\n" not in text.replace(b"\r\n", b"")
    commit_all(project)
    assert runner.install("--yes") == 0
    assert runner.lines[0] == "Plan: nothing to do."
