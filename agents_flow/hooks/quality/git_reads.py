"""The git reads of the quality gate: file content at a revision, tree listings and ignore rules.

A git call that fails is logged and gives None; the engine then checks the file as new.
"""

import logging
import subprocess
from collections.abc import Iterable
from pathlib import Path

GIT_TIMEOUT_SECONDS = 10
INDEX_REVISION = ""
"""`git show :<path>`: the staged content."""
LOGGER = logging.getLogger(__name__)


def git_bytes(
    root: Path, args: list[str], accepted: tuple[int, ...] = (0,), stdin: bytes | None = None
) -> bytes | None:
    """Raw stdout of git, or None when it cannot run or exits with a code outside `accepted`."""
    try:
        done = subprocess.run(
            ["git", *args],
            cwd=root,
            input=stdin,
            capture_output=True,
            timeout=GIT_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as error:
        LOGGER.warning("agents-flow: quality gate: git %s failed in %s: %s", args[0], root, error)
        return None
    if done.returncode not in accepted:
        stderr = done.stderr.decode("utf-8", errors="replace").strip()
        LOGGER.warning("agents-flow: quality gate: git %s exited %s: %s", args[0], done.returncode, stderr)
        return None
    return done.stdout


def entries(raw: bytes | None) -> frozenset[str]:
    """NUL-separated output as a set of paths; empty when git failed."""
    if raw is None:
        return frozenset()
    return frozenset(item for item in raw.decode("utf-8", errors="replace").split("\0") if item)


def has_commit(root: Path) -> bool:
    """True when the repository has a `HEAD` commit."""
    return git_bytes(root, ["rev-parse", "--verify", "--quiet", "HEAD^{commit}"], (0, 1)) not in (None, b"")


def tree_files(root: Path, revision: str) -> frozenset[str]:
    """Every file path in the tree of a revision."""
    return entries(git_bytes(root, ["ls-tree", "-r", "-z", "--name-only", "--full-tree", revision]))


def file_at(root: Path, revision: str, path: str) -> str | None:
    """Text of `path` at a revision (`INDEX_REVISION` for the staged content), or None."""
    raw = git_bytes(root, ["show", f"{revision}:{path}"])
    return None if raw is None else raw.decode("utf-8", errors="replace")


def ignored(root: Path, paths: Iterable[str]) -> frozenset[str]:
    """The paths that git ignore rules exclude (exit 1 means none is ignored)."""
    listed = list(paths)
    if not listed:
        return frozenset()
    names = "\0".join(listed).encode("utf-8") + b"\0"
    return entries(git_bytes(root, ["check-ignore", "-z", "--stdin"], (0, 1), names))
