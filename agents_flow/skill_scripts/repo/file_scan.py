"""Line-based reading of project files for the repo scans: lines, line matches, globs."""

import logging
import re
from collections.abc import Iterator
from pathlib import Path

LOGGER = logging.getLogger(__name__)
SKIPPED_FOLDERS = frozenset(
    {"node_modules", "venv", "__pycache__", "dist", "build", "target", "coverage", "vendor", "site-packages"}
)


def is_skipped(name: str) -> bool:
    """True for hidden folders and dependency or build output folders."""
    return name.startswith(".") or name in SKIPPED_FOLDERS


def numbered_lines(root: Path, rel: str) -> list[tuple[int, str]]:
    """(1-based number, text) of each line of a project file; empty when it cannot be read."""
    path = root / rel
    if not path.is_file():
        return []
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        LOGGER.warning("agents-flow: %s unreadable: %s", rel, error)
        return []
    return list(enumerate(text.splitlines(), start=1))


def line_matches(root: Path, rel: str, pattern: re.Pattern[str]) -> Iterator[tuple[int, re.Match[str]]]:
    """(line number, match) for each line of the file that `pattern` matches."""
    for number, text in numbered_lines(root, rel):
        if found := pattern.search(text):
            yield number, found


def files_like(root: Path, *globs: str) -> list[str]:
    """Project-relative paths of the files that match any of the globs, sorted."""
    found = {
        path.relative_to(root).as_posix() for glob in globs for path in root.glob(glob) if path.is_file()
    }
    return sorted(found)
