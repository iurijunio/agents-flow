"""`run_uninstall`: removal of what the manifest owns."""

from pathlib import Path

import pytest

from agents_flow.install.commands.options import RunStoppedError
from tests.install.commands.conftest import Runner, ScriptedPrompter, commit_all, git


def test_clean_removal(runner: Runner, project: Path) -> None:
    (project / "docs").mkdir()
    (project / "docs" / "product.md").write_text("# Product\n", encoding="utf-8")
    (project / ".agents-flow").mkdir()
    (project / ".agents-flow" / "config.toml").write_text("filter_line_cap = 70\n", encoding="utf-8")
    commit_all(project)
    pristine = git(project, "rev-parse", "HEAD").strip()
    assert runner.install("--yes") == 0
    commit_all(project)
    assert runner.uninstall("--yes") == 0
    assert git(project, "status", "--porcelain", "--untracked-files=all", "--", ".") != ""
    assert git(project, "diff", pristine, "--stat") == ""
    assert (project / "docs" / "product.md").is_file()
    assert (project / ".agents-flow" / "config.toml").is_file()
    assert not (project / ".agents-flow" / "manifest.json").exists()


def test_edited_kit_file_removed_only_on_yes(runner: Runner, project: Path) -> None:
    assert runner.install("--yes") == 0
    agent = project / ".claude" / "agents" / "builder.md"
    agent.write_text("mine\n", encoding="utf-8")
    commit_all(project)
    assert runner.uninstall("--yes") == 0
    assert agent.read_text(encoding="utf-8") == "mine\n"


def test_edited_kit_file_removed_when_user_says_yes(runner: Runner, project: Path) -> None:
    assert runner.install("--yes") == 0
    agent = project / ".claude" / "agents" / "builder.md"
    agent.write_text("mine\n", encoding="utf-8")
    commit_all(project)
    assert runner.uninstall(prompter=ScriptedPrompter({"Remove it": True, "Apply": True})) == 0
    assert not agent.exists()


def test_not_installed_stops(runner: Runner) -> None:
    with pytest.raises(RunStoppedError, match="not installed"):
        runner.uninstall("--yes")
