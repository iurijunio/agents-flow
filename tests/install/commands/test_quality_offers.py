"""Quality offers at install, and the "Pre-commit" scenarios of stage 7 end to end."""

import subprocess
from pathlib import Path

import pytest

from agents_flow.install.manifest import PRE_COMMIT_KIT, PRE_COMMIT_MANUAL, read_manifest
from agents_flow.install.pre_commit import ENTRY_CALL, MARKER
from agents_flow.install.vendor import QUALITY_ENTRY
from tests.install.commands.conftest import GIT_USER, Runner, ScriptedPrompter, git

HOOK_YES = ScriptedPrompter({"pre-commit hook": True})
HUSKY = "#!/bin/sh\nnpx lint-staged\n"
STUB_ENGINE = """import subprocess
import sys

names = subprocess.run(
    ["git", "diff", "--cached", "--name-only"], capture_output=True, text=True, check=True
).stdout.split()
show = [subprocess.run(["git", "show", ":" + name], capture_output=True, text=True) for name in names]
staged = [done.stdout for done in show]
sys.exit(1 if any("BAD" in text for text in staged) else 0)
"""


def hook_file(project: Path) -> Path:
    return project / ".git" / "hooks" / "pre-commit"


def snapshot(project: Path) -> None:
    """Commit every file without running the hooks (the real gate entry is written in stage 7 T3)."""
    git(project, "add", "-A")
    git(project, "commit", "-q", "--no-verify", "--allow-empty", "-m", "snapshot")


def commit(project: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *GIT_USER, "commit", "-qm", "change"],
        cwd=project,
        capture_output=True,
        text=True,
        check=False,
    )


def test_accepted_offer_writes_the_marked_hook(runner: Runner, project: Path) -> None:
    assert runner.install(prompter=ScriptedPrompter({"pre-commit hook": True, "Apply": True})) == 0
    assert MARKER in hook_file(project).read_text(encoding="utf-8")
    manifest = read_manifest(project)
    assert manifest is not None
    assert manifest.install.pre_commit == PRE_COMMIT_KIT
    assert manifest.install.quality_baseline == git(project, "rev-parse", "HEAD").strip()
    assert ".git/hooks/pre-commit" not in manifest.files


def test_yes_adds_no_hook_and_lists_the_offers(runner: Runner, project: Path) -> None:
    assert runner.install("--yes") == 0
    assert not hook_file(project).exists()
    assert "offered, not added: pre-commit hook (quality gate on the staged code)" in runner.lines
    assert any(line.startswith("offered, not added: English check") for line in runner.lines)
    snapshot(project)
    prompter = ScriptedPrompter()
    assert runner.install(prompter=prompter) == 0
    assert not any("pre-commit" in question or "English" in question for question in prompter.asked)


def test_staged_content_blocks_the_commit(runner: Runner, project: Path) -> None:
    assert runner.install("--yes", prompter=HOOK_YES) == 0
    (project / QUALITY_ENTRY).write_text(STUB_ENGINE, encoding="utf-8")
    snapshot(project)
    code = project / "app.py"
    code.write_text("BAD = 1\n", encoding="utf-8")
    git(project, "add", "app.py")
    code.write_text("good = 1\n", encoding="utf-8")
    assert commit(project).returncode != 0
    git(project, "add", "app.py")
    assert commit(project).returncode == 0


def test_husky_hook_is_kept_and_status_wants_the_line(runner: Runner, project: Path) -> None:
    husky = project / ".husky" / "pre-commit"
    husky.parent.mkdir()
    husky.write_bytes(HUSKY.encode())
    git(project, "config", "core.hooksPath", ".husky")
    snapshot(project)
    assert runner.install("--yes", prompter=HOOK_YES) == 0
    assert husky.read_bytes() == HUSKY.encode()
    assert any(ENTRY_CALL in line for line in runner.lines)
    manifest = read_manifest(project)
    assert manifest is not None and manifest.install.pre_commit == PRE_COMMIT_MANUAL
    snapshot(project)
    assert runner.status() == 1
    assert any(line.startswith("pre-commit line missing in .husky/pre-commit") for line in runner.lines)
    husky.write_bytes((HUSKY + f"python {ENTRY_CALL} || exit 1\n").encode())
    snapshot(project)
    assert runner.status() == 0


def test_update_rewrites_a_stale_hook_and_status_flags_it(runner: Runner, project: Path) -> None:
    assert runner.install("--yes", prompter=HOOK_YES) == 0
    snapshot(project)
    hook_file(project).write_bytes(f"#!/bin/sh\n{MARKER}\nexec /old/python {ENTRY_CALL}\n".encode())
    assert runner.status() == 1
    assert any(line.startswith("pre-commit hook stale") for line in runner.lines)
    prompter = ScriptedPrompter()
    assert runner.install("--yes", prompter=prompter) == 0
    assert not any("pre-commit" in question for question in prompter.asked)
    assert "/old/python" not in hook_file(project).read_text(encoding="utf-8")
    hook_file(project).unlink()
    assert runner.status() == 1
    assert any(line.startswith("pre-commit hook missing") for line in runner.lines)


@pytest.mark.parametrize(("marked", "kept"), [(True, False), (False, True)])
def test_uninstall_removes_only_the_marked_hook(
    runner: Runner, project: Path, marked: bool, kept: bool
) -> None:
    assert runner.install("--yes", prompter=HOOK_YES) == 0
    if not marked:
        hook_file(project).write_bytes(HUSKY.encode())
    snapshot(project)
    assert runner.uninstall("--yes") == 0
    assert hook_file(project).exists() is kept
    assert (project / ".git" / "hooks").is_dir()


def test_uninstall_prints_the_manual_line_to_remove(runner: Runner, project: Path) -> None:
    hook_file(project).write_bytes((HUSKY + f"python {ENTRY_CALL} || exit 1\n").encode())
    assert runner.install("--yes", prompter=HOOK_YES) == 0
    snapshot(project)
    assert runner.uninstall("--yes") == 0
    assert "  remove this by hand:" in runner.lines
    assert hook_file(project).exists()


def test_english_yes_writes_the_config_once(runner: Runner, project: Path) -> None:
    assert runner.install("--yes", prompter=ScriptedPrompter({"English": True})) == 0
    config = (project / ".agents-flow" / "config.toml").read_text(encoding="utf-8")
    assert "[quality]\nenglish = true" in config
    snapshot(project)
    prompter = ScriptedPrompter()
    assert runner.install("--yes", prompter=prompter) == 0
    assert not any("English" in question for question in prompter.asked)


def test_not_a_repository_gets_no_hook_offer(runner: Runner, project: Path) -> None:
    prompter = ScriptedPrompter()
    runner.project = project.parent / "plain"
    runner.project.mkdir()
    (runner.project / ".claude").mkdir()
    assert runner.install("--yes", prompter=prompter) == 0
    assert not any("pre-commit" in question for question in prompter.asked)
