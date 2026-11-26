"""Read and extend the active work file (`docs/work/<id>-<slug>.md`).

This module holds the markers of the work file; `work_format.py` holds the rules that use them.
Sections are `## <Title>` headings. An item goes on over the indented lines below it.
"""

import logging
from pathlib import Path, PurePosixPath

WORK_FOLDER = Path("docs") / "work"
WORK_SUFFIX = ".md"
HEADING = "## "
ITEM = "- "
OPEN_TASK = "- [ ] "
DONE_TASK = "- [x] "
PARKED_TASK = "- [!] "
TASK_MARKERS = (OPEN_TASK, DONE_TASK, PARKED_TASK)
PARKED_LABEL = "parked:"
PARKED_REASON = "— " + PARKED_LABEL
MODE_PREFIX = "Mode:"
AUTONOMOUS_MODE = "Mode: autonomous"
AUTONOMOUS_SKILL = "autonomous"
GOAL = "Goal"
TASKS = "Tasks"
LEDGER = "Ledger"
LOGGER = logging.getLogger(__name__)


def active_work_files(root: Path) -> list[Path]:
    """Work files of the project, sorted by name."""
    return sorted((root / WORK_FOLDER).glob("*" + WORK_SUFFIX))


def is_work_file(rel: str) -> bool:
    """True for a project-relative `docs/work/<name>.md` path."""
    path = PurePosixPath(rel)
    return path.parent == PurePosixPath(WORK_FOLDER.as_posix()) and path.suffix == WORK_SUFFIX


def read_work_lines(path: Path) -> list[str] | None:
    """The lines of a work file, or None (logged) when it cannot be read."""
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as error:
        LOGGER.warning("agents-flow: work file %s unreadable: %s", path, error)
        return None


def section_bounds(lines: list[str], title: str) -> tuple[int, int] | None:
    """Index of the first body line and the end of a section, or None when it is missing."""
    starts = [index for index, line in enumerate(lines) if line.rstrip() == HEADING + title]
    if not starts:
        return None
    start = starts[0] + 1
    ends = [index for index in range(start, len(lines)) if lines[index].startswith(HEADING)]
    return start, ends[0] if ends else len(lines)


def section(lines: list[str], title: str) -> list[str]:
    """Body lines of a section; empty when it is missing."""
    bounds = section_bounds(lines, title)
    return lines[bounds[0] : bounds[1]] if bounds else []


def items(lines: list[str]) -> list[str]:
    """Top-level list items, each joined with its indented lines into one line."""
    joined: list[str] = []
    for line in lines:
        if line.startswith(ITEM):
            joined.append(line.rstrip())
        elif joined and line.startswith(" ") and line.strip():
            joined[-1] += " " + line.strip()
    return joined


def is_mode_line(line: str) -> bool:
    """True for a `Mode:` line."""
    return line.strip().startswith(MODE_PREFIX)


def goal(lines: list[str]) -> str:
    """The goal paragraph as one line, without the mode line."""
    return " ".join(line.strip() for line in section(lines, GOAL) if line.strip() and not is_mode_line(line))


def is_autonomous(lines: list[str]) -> bool:
    """True when the goal section has the `Mode: autonomous` line."""
    return any(line.strip() == AUTONOMOUS_MODE for line in section(lines, GOAL))


def tasks_with(lines: list[str], marker: str) -> list[str]:
    """Tasks that start with `marker`, without it."""
    return [item.removeprefix(marker) for item in items(section(lines, TASKS)) if item.startswith(marker)]


def open_tasks(lines: list[str]) -> list[str]:
    """Unchecked tasks, without the checkbox. Parked tasks are not open."""
    return tasks_with(lines, OPEN_TASK)


def parked_tasks(lines: list[str]) -> list[str]:
    """Parked tasks, without the marker."""
    return tasks_with(lines, PARKED_TASK)


def last_ledger_entry(lines: list[str]) -> str:
    """The last ledger entry without its bullet, or '' when the ledger is empty."""
    entries = items(section(lines, LEDGER))
    return entries[-1].removeprefix(ITEM) if entries else ""


def with_ledger_entry(lines: list[str], entry: str) -> list[str]:
    """The lines with `entry` added after the last ledger line; a missing ledger is created."""
    bounds = section_bounds(lines, LEDGER)
    if bounds is None:
        return [*lines, "", HEADING + LEDGER, entry]
    start, end = bounds
    last = max((index for index in range(start, end) if lines[index].strip()), default=start - 1)
    return [*lines[: last + 1], entry, *lines[last + 1 :]]
