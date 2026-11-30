"""The content a check reads: the file on disk, the staged file, or the `HEAD` file of a legacy path.

A file is legacy when it is in the tree of the manifest `quality_baseline` commit; its `HEAD`
version is the old content the no-worse compare uses. No baseline: every file is new.
"""

import logging
from dataclasses import dataclass
from pathlib import Path

from agents_flow.hooks.quality.git_reads import INDEX_REVISION, file_at, has_commit, tree_files
from agents_flow.hooks.quality.model import Source

HEAD = "HEAD"
LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class LegacyTrees:
    """Files of the baseline tree and of the `HEAD` tree; both empty when there is no baseline."""

    baseline: frozenset[str] = frozenset()
    head: frozenset[str] = frozenset()


def legacy_trees(root: Path, baseline: str) -> LegacyTrees:
    """The trees the legacy compare needs. A missing baseline or `HEAD` gives empty trees."""
    if not baseline or not has_commit(root):
        return LegacyTrees()
    baseline_files = tree_files(root, baseline)
    return LegacyTrees(baseline_files, tree_files(root, HEAD) if baseline_files else frozenset())


def old_text(root: Path, trees: LegacyTrees, path: str) -> str | None:
    """`HEAD` text of a legacy file; None for a new file, or a legacy file missing from `HEAD`."""
    if path not in trees.baseline or path not in trees.head:
        return None
    return file_at(root, HEAD, path)


def worktree_text(root: Path, path: str) -> str | None:
    """Text of the file on disk; None when it is gone (a deleted file has nothing to check)."""
    full = root / path
    if not full.is_file():
        return None
    try:
        return full.read_bytes().decode("utf-8", errors="replace")
    except OSError as error:
        LOGGER.warning("agents-flow: quality gate could not read %s: %s", path, error)
        return None


def current_text(root: Path, path: str, source: Source) -> str | None:
    """Text to check: from disk or from the git index."""
    if source is Source.STAGED:
        return file_at(root, INDEX_REVISION, path)
    return worktree_text(root, path)
