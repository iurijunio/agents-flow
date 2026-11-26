"""Read and extend the active work file (`docs/work/<id>-<slug>.md`, format D3 in docs/design.md).

Sections are `## <Title>` headings. Tasks are `- [ ]` / `- [x]` items; ledger entries are `- `
items. An item goes on over the indented lines below it.
"""

from pathlib import Path

WORK_FOLDER = Path("docs") / "work"
HEADING = "## "
ITEM = "- "
OPEN_TASK = "- [ ] "
GOAL = "Goal"
TASKS = "Tasks"
LEDGER = "Ledger"


def active_work_files(root: Path) -> list[Path]:
    """Work files of the project, sorted by name."""
    return sorted((root / WORK_FOLDER).glob("*.md"))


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


def goal(lines: list[str]) -> str:
    """The goal paragraph as one line."""
    return " ".join(line.strip() for line in section(lines, GOAL) if line.strip())


def open_tasks(lines: list[str]) -> list[str]:
    """Unchecked tasks, without the checkbox."""
    return [
        item.removeprefix(OPEN_TASK) for item in items(section(lines, TASKS)) if item.startswith(OPEN_TASK)
    ]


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
