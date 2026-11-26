import subprocess
from pathlib import Path

from agents_flow.hooks.repo_files import changed_files, parse_status, untracked_files


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


def init_repo(root: Path) -> None:
    git(root, "init", "-q")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "test")
    (root / "kept.txt").write_text("a", encoding="utf-8")
    git(root, "add", "kept.txt")
    git(root, "commit", "-q", "-m", "init")


def test_untracked_files_lists_new_files_only(tmp_path: Path) -> None:
    init_repo(tmp_path)
    (tmp_path / "new.tmp").write_text("x", encoding="utf-8")
    assert untracked_files(tmp_path) == ("new.tmp",)


def test_untracked_files_respects_gitignore(tmp_path: Path) -> None:
    init_repo(tmp_path)
    (tmp_path / ".gitignore").write_text("*.log\n", encoding="utf-8")
    (tmp_path / "run.log").write_text("x", encoding="utf-8")
    assert untracked_files(tmp_path) == (".gitignore",)


def test_changed_files_includes_modified_and_untracked(tmp_path: Path) -> None:
    init_repo(tmp_path)
    (tmp_path / "kept.txt").write_text("b", encoding="utf-8")
    (tmp_path / "added.py").write_text("x", encoding="utf-8")
    assert sorted(changed_files(tmp_path)) == ["added.py", "kept.txt"]


def test_no_repository_gives_empty_tuple(tmp_path: Path) -> None:
    assert untracked_files(tmp_path) == ()


def test_parse_status_skips_old_path_of_a_rename() -> None:
    assert parse_status(("R  new.py", "old.py", " M other.py")) == ("new.py", "other.py")


def test_parse_status_skips_old_path_of_a_worktree_rename() -> None:
    assert parse_status((" R new.py", "old.py")) == ("new.py",)
