"""The shared last steps: git check, ask, apply."""

from pathlib import Path

from agents_flow.install.commands.apply_step import check_dirty, confirm_and_apply
from agents_flow.install.commands.options import RunOptions
from agents_flow.install.plan.actions import CHANGE, CREATE, Action, Plan
from tests.install.commands.conftest import ScriptedPrompter

PLAN = Plan((Action(CREATE, "new.txt", None, "x\n"),))


def options(target: Path, **flags: bool) -> RunOptions:
    return RunOptions(target, target, ("claude",), "python", **flags)


def test_not_a_repo_only_warns(tmp_path: Path) -> None:
    plan = Plan((Action(CHANGE, "a.txt", "a", "b"),))
    assert check_dirty(options(tmp_path), plan) == [
        "warning: not a git repository; changes cannot be reviewed with git diff"
    ]


def test_no_answers_nothing(tmp_path: Path) -> None:
    lines: list[str] = []
    assert confirm_and_apply(options(tmp_path), ScriptedPrompter(), lines.append, PLAN) == 0
    assert lines == ["Nothing written."]
    assert not (tmp_path / "new.txt").exists()


def test_yes_applies(tmp_path: Path) -> None:
    lines: list[str] = []
    assert confirm_and_apply(options(tmp_path, yes=True), ScriptedPrompter(), lines.append, PLAN) == 0
    assert (tmp_path / "new.txt").read_text(encoding="utf-8") == "x\n"


def test_dry_run_writes_nothing(tmp_path: Path) -> None:
    assert confirm_and_apply(options(tmp_path, dry_run=True), ScriptedPrompter(), print, PLAN) == 0
    assert not (tmp_path / "new.txt").exists()
