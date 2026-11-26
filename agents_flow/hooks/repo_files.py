"""Files git sees in the project: untracked files and files changed since the last commit.

A project without git, or a git call that fails, gives an empty tuple; the failure is logged.
"""

import logging
import subprocess
from pathlib import Path

GIT_TIMEOUT_SECONDS = 10
RENAME_CODES = frozenset("RC")
LOGGER = logging.getLogger(__name__)


def git_entries(root: Path, *args: str) -> tuple[str, ...]:
    """Run git with NUL-separated output and return its entries."""
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=GIT_TIMEOUT_SECONDS,
            check=True,
        )
    except (OSError, subprocess.SubprocessError) as error:
        LOGGER.warning("agents-flow: git %s failed in %s: %s", args[0], root, error)
        return ()
    return tuple(entry for entry in result.stdout.split("\0") if entry)


def untracked_files(root: Path) -> tuple[str, ...]:
    """Untracked files that `.gitignore` does not exclude, relative to the root."""
    return git_entries(root, "ls-files", "--others", "--exclude-standard", "-z")


def parse_status(entries: tuple[str, ...]) -> tuple[str, ...]:
    """Paths from `git status --porcelain=v1 -z`. A rename or copy is followed by its old path."""
    paths: list[str] = []
    skip_next = False
    for entry in entries:
        if skip_next:
            skip_next = False
            continue
        paths.append(entry[3:])
        skip_next = bool(RENAME_CODES & set(entry[:2]))
    return tuple(paths)


def changed_files(root: Path) -> tuple[str, ...]:
    """Staged, unstaged and untracked paths, relative to the root."""
    return parse_status(git_entries(root, "status", "--porcelain=v1", "-z", "--untracked-files=all"))
