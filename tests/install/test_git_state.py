"""Git state readers."""

from pathlib import Path

from agents_flow.install.git_state import (
    clone_version,
    dirty_paths,
    head_commit,
    is_git_repo,
    is_tracked,
)
from tests.install.commands.conftest import commit_all, git


def test_dirty_and_tracked(tmp_path: Path) -> None:
    git(tmp_path, "init", "-q")
    (tmp_path / "a.txt").write_text("a\n", encoding="utf-8")
    commit_all(tmp_path)
    (tmp_path / "a.txt").write_text("b\n", encoding="utf-8")
    (tmp_path / "new.txt").write_text("n\n", encoding="utf-8")
    assert is_git_repo(tmp_path)
    assert dirty_paths(tmp_path, ["a.txt", "new.txt", "missing.txt"]) == ["a.txt"]
    assert is_tracked(tmp_path, "a.txt")
    assert not is_tracked(tmp_path, "new.txt")


def test_not_a_repo(tmp_path: Path) -> None:
    assert not is_git_repo(tmp_path)


def test_clone_version(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "9.9"\n', encoding="utf-8")
    assert clone_version(tmp_path).version == "9.9"
    assert clone_version(tmp_path / "none").version == "unknown"


def test_dirty_paths_none_when_git_fails(tmp_path: Path) -> None:
    assert dirty_paths(tmp_path, ["a.txt"]) is None


def test_head_commit_is_empty_without_commits(tmp_path: Path) -> None:
    git(tmp_path, "init", "-q")
    assert head_commit(tmp_path) == ""
    commit_all(tmp_path)
    assert head_commit(tmp_path) == git(tmp_path, "rev-parse", "HEAD").strip()
