"""Read git state: uncommitted files in the target, tracked files, the clone's kit version."""

import subprocess
import tomllib
from collections.abc import Iterable
from pathlib import Path

from agents_flow.install.manifest import KitVersion

UNKNOWN = "unknown"
STATUS_PREFIX = 3  # "XY " before the path in `git status --porcelain`


def git(folder: Path, *args: str) -> str | None:
    """Output of a git command in `folder`, or None when git fails or is missing."""
    try:
        done = subprocess.run(
            ["git", "-C", str(folder), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
    except OSError:  # swallow: no git on PATH reads as "not a repository"
        return None
    return done.stdout if done.returncode == 0 else None


def is_git_repo(folder: Path) -> bool:
    """True when `folder` is inside a git work tree."""
    return (git(folder, "rev-parse", "--is-inside-work-tree") or "").strip() == "true"


def dirty_paths(target: Path, paths: Iterable[str]) -> list[str] | None:
    """The given project-relative paths with uncommitted changes (untracked files excluded).

    None when git status fails, so the caller can stop instead of reading it as "clean".
    """
    wanted = sorted(set(paths))
    if not wanted:
        return []
    output = git(target, "status", "--porcelain", "--untracked-files=no", "--", *wanted)
    if output is None:
        return None
    lines = [line for line in output.splitlines() if len(line) > STATUS_PREFIX]
    return sorted({line[STATUS_PREFIX:].strip().strip('"') for line in lines})


def is_tracked(target: Path, path: str) -> bool:
    """True when git tracks the project-relative path."""
    return git(target, "ls-files", "--error-unmatch", "--", path) is not None


def head_commit(folder: Path) -> str:
    """The commit HEAD points to, or "" when there is none (no commit, or not a repository)."""
    return (git(folder, "rev-parse", "--verify", "--quiet", "HEAD") or "").strip()


def clone_version(clone: Path) -> KitVersion:
    """Package version from `pyproject.toml`, the clone commit and whether the clone has changes."""
    try:
        data = tomllib.loads((clone / "pyproject.toml").read_text(encoding="utf-8"))
        version = str(data["project"]["version"])
    except (OSError, KeyError, tomllib.TOMLDecodeError):  # swallow: version shown as unknown
        version = UNKNOWN
    commit = (git(clone, "rev-parse", "HEAD") or UNKNOWN).strip()
    dirty = bool((git(clone, "status", "--porcelain", "--untracked-files=no") or "").strip())
    return KitVersion(version, commit, dirty)
