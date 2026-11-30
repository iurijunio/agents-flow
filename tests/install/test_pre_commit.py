"""Pre-commit hook location, text, plan actions and drift."""

from pathlib import Path

import pytest

from agents_flow.install.manifest import PRE_COMMIT_KIT, PRE_COMMIT_MANUAL
from agents_flow.install.plan.actions import CREATE, MANUAL, REMOVE, REMOVE_BY_HAND, SKIP
from agents_flow.install.pre_commit import (
    ENTRY_CALL,
    LINE_MISSING,
    MARKER,
    MISSING,
    STALE,
    HookPlace,
    hook_drift,
    hook_mode,
    hook_place,
    hook_text,
    install_actions,
    manual_line,
    removal_actions,
)
from tests.install.commands.conftest import commit_all, git

PYTHON = "C:\\Tools\\py thon\\python.exe"


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q")
    return tmp_path


def place_in(repo: Path) -> HookPlace:
    place = hook_place(repo)
    assert place is not None
    return place


def test_default_place_is_the_git_folder(repo: Path) -> None:
    place = place_in(repo)
    assert (place.rel, place.writable) == (".git/hooks/pre-commit", True)


def test_versioned_hooks_folder_is_not_writable(repo: Path) -> None:
    git(repo, "config", "core.hooksPath", ".husky")
    place = place_in(repo)
    assert (place.rel, place.writable) == (".husky/pre-commit", False)


def test_ignored_hooks_folder_is_writable(repo: Path) -> None:
    git(repo, "config", "core.hooksPath", ".hooks")
    (repo / ".gitignore").write_text(".hooks/\n", encoding="utf-8", newline="\n")
    assert place_in(repo).writable


def test_hooks_outside_the_project_are_shown_absolute(repo: Path, tmp_path: Path) -> None:
    sub = repo / "app"
    sub.mkdir()
    place = place_in(sub)
    assert (place.rel, place.writable) == ("", False)
    assert place.shown.endswith(".git/hooks/pre-commit")


def test_not_a_repository_has_no_place(tmp_path: Path) -> None:
    assert hook_place(tmp_path / "none") is None


def test_hook_text_has_the_marker_and_a_quoted_posix_python() -> None:
    text = hook_text(PYTHON)
    assert text.startswith("#!/bin/sh\n")
    assert MARKER in text
    assert f"exec 'C:/Tools/py thon/python.exe' {ENTRY_CALL}\n" in text


def test_mode_is_manual_for_a_foreign_hook(repo: Path) -> None:
    place = place_in(repo)
    assert hook_mode(place) == PRE_COMMIT_KIT
    place.path.write_text(hook_text(PYTHON), encoding="utf-8", newline="\n")
    assert hook_mode(place) == PRE_COMMIT_KIT
    place.path.write_text("#!/bin/sh\nnpx lint-staged\n", encoding="utf-8", newline="\n")
    assert hook_mode(place) == PRE_COMMIT_MANUAL


def test_install_actions_write_or_ask_for_the_line(repo: Path) -> None:
    place = place_in(repo)
    (write,) = install_actions(place, PRE_COMMIT_KIT, PYTHON, "python3")
    assert (write.kind, write.git_hook) == (CREATE, True)
    place.path.write_text(write.after or "", encoding="utf-8", newline="\n")
    assert install_actions(place, PRE_COMMIT_KIT, PYTHON, "python3")[0].kind == SKIP
    place.path.write_text("#!/bin/sh\nnpx lint-staged\n", encoding="utf-8", newline="\n")
    (manual,) = install_actions(place, PRE_COMMIT_MANUAL, PYTHON, "python3")
    assert (manual.kind, manual.detail) == (MANUAL, manual_line("python3"))
    place.path.write_text(f"#!/bin/sh\n{manual_line('python3')}\n", encoding="utf-8", newline="\n")
    assert install_actions(place, PRE_COMMIT_MANUAL, PYTHON, "python3") == ()


def test_removal_needs_the_marker(repo: Path) -> None:
    place = place_in(repo)
    assert removal_actions(place, PRE_COMMIT_KIT) == ()
    place.path.write_text(hook_text(PYTHON), encoding="utf-8", newline="\n")
    (remove,) = removal_actions(place, PRE_COMMIT_KIT)
    assert (remove.kind, remove.path, remove.git_hook) == (REMOVE, ".git/hooks/pre-commit", True)
    place.path.write_text("#!/bin/sh\nnpx lint-staged\n", encoding="utf-8", newline="\n")
    assert removal_actions(place, PRE_COMMIT_KIT) == ()


def test_manual_removal_prints_the_line(repo: Path) -> None:
    place = place_in(repo)
    line = manual_line("python3")
    place.path.write_text(f"#!/bin/sh\nnpx lint-staged\n{line}\n", encoding="utf-8", newline="\n")
    (action,) = removal_actions(place, PRE_COMMIT_MANUAL)
    assert (action.kind, action.detail, action.note) == (MANUAL, line, REMOVE_BY_HAND)


def test_drift_codes(repo: Path) -> None:
    commit_all(repo)
    place = place_in(repo)
    assert hook_drift(place, PRE_COMMIT_KIT, PYTHON) == MISSING
    place.path.write_text(hook_text("/old/python"), encoding="utf-8", newline="\n")
    assert hook_drift(place, PRE_COMMIT_KIT, PYTHON) == STALE
    place.path.write_text(hook_text(PYTHON), encoding="utf-8", newline="\n")
    assert hook_drift(place, PRE_COMMIT_KIT, PYTHON) == ""
    place.path.write_text("#!/bin/sh\nnpx lint-staged\n", encoding="utf-8", newline="\n")
    assert hook_drift(place, PRE_COMMIT_MANUAL, PYTHON) == LINE_MISSING
