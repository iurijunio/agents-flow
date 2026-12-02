"""Mechanical edits of the work file: task marks, parked reasons and ledger lines.

Every function takes the file lines and returns new lines; nothing here reads or writes files.
A task is a `## Tasks` item that starts with a task marker and its id, plus its indented lines.
"""

import re

from agents_flow.formats.work_file import (
    DONE_TASK,
    ITEM,
    LEDGER,
    OPEN_TASK,
    PARKED_REASON,
    PARKED_TASK,
    TASK_MARKERS,
    TASKS,
    section,
    section_bounds,
    with_ledger_entry,
)
from agents_flow.formats.work_format import PARKED_REASON_TEXT
from agents_flow.skill_scripts.common.errors import UsageError

TASK_ID = re.compile(r"T\d+")
STATE_MARKERS = {"done": DONE_TASK, "open": OPEN_TASK}
FIELD_SEPARATOR = " — "
PATH_FIELDS = ("files:", "tests:")
NO_PATH = "none"
NOT_IN_PATH = set(" *?")


def task_start(line: str, task_id: str) -> bool:
    """True when the line opens the item of `task_id`."""
    return any(re.match(re.escape(marker + task_id) + r"\b", line) for marker in TASK_MARKERS)


def task_span(lines: list[str], task_id: str) -> tuple[int, int]:
    """First and past-the-end line index of the task; UsageError when it is missing."""
    start, end = section_bounds(lines, TASKS) or (0, 0)
    first = next((index for index in range(start, end) if task_start(lines[index], task_id)), None)
    if first is None:
        raise UsageError(f"task {task_id} is not in the {TASKS} section")
    last = first + 1
    while last < end and lines[last].startswith(" ") and lines[last].strip():
        last += 1
    return first, last


def task_marker(lines: list[str], task_id: str) -> str:
    """The marker of the task (`- [ ] `, `- [x] ` or `- [!] `)."""
    line = lines[task_span(lines, task_id)[0]]
    return next(marker for marker in TASK_MARKERS if line.startswith(marker))


def with_marker(lines: list[str], task_id: str, marker: str) -> list[str]:
    """The lines with the task's marker replaced by `marker`."""
    first, _ = task_span(lines, task_id)
    old = task_marker(lines, task_id)
    return [*lines[:first], marker + lines[first].removeprefix(old), *lines[first + 1 :]]


def without_parked_reason(lines: list[str], task_id: str) -> list[str]:
    """The lines with the task's parked suffix (and the lines it wraps onto) removed."""
    first, last = task_span(lines, task_id)
    for index in range(first, last):
        if found := PARKED_REASON_TEXT.search(lines[index]):
            return [*lines[:index], lines[index][: found.start()].rstrip(), *lines[last:]]
    return lines


def with_parked_reason(lines: list[str], task_id: str, reason: str) -> list[str]:
    """The lines with the parked reason suffix after the task's last line."""
    _, last = task_span(lines, task_id)
    return [*lines[: last - 1], f"{lines[last - 1].rstrip()} {PARKED_REASON} {reason}", *lines[last:]]


def marked(lines: list[str], task_id: str, state: str) -> list[str]:
    """The task set to `done` or `open`; a parked reason is removed."""
    return with_marker(without_parked_reason(lines, task_id), task_id, STATE_MARKERS[state])


def parked(lines: list[str], task_id: str, reason: str) -> list[str]:
    """The task set to parked with `reason`; an older reason is replaced."""
    cleared = without_parked_reason(lines, task_id)
    return with_marker(with_parked_reason(cleared, task_id, reason), task_id, PARKED_TASK)


def unparked(lines: list[str], task_id: str) -> list[str]:
    """The parked task set to open. An open task stays as it is; a done task is a UsageError."""
    marker = task_marker(lines, task_id)
    if marker == DONE_TASK:
        raise UsageError(f"task {task_id} is done, not parked")
    return marked(lines, task_id, "open")


def task_text(lines: list[str], task_id: str) -> str:
    """The task item with its wrapped lines joined by one space."""
    first, last = task_span(lines, task_id)
    return " ".join(line.strip() for line in lines[first:last])


def field_paths(value: str) -> list[str]:
    """The paths of one `files:` or `tests:` value; words, `none` and globs are skipped."""
    items = (item.strip().rstrip(".").strip("`") for item in value.split(","))
    return [item for item in items if item and item != NO_PATH and not set(item) & NOT_IN_PATH]


def listed_paths(lines: list[str], task_id: str) -> list[str]:
    """The paths in the task's `files:` and `tests:` fields, in order, once each."""
    found: list[str] = []
    for segment in task_text(lines, task_id).split(FIELD_SEPARATOR)[1:]:
        field = next((name for name in PATH_FIELDS if segment.startswith(name)), None)
        if field:
            found.extend(field_paths(segment.removeprefix(field)))
    return list(dict.fromkeys(found))


def open_before(lines: list[str], task_id: str) -> list[str]:
    """Ids of the open (not parked) tasks listed before `task_id`."""
    start, _ = task_span(lines, task_id)
    begin = (section_bounds(lines, TASKS) or (0, 0))[0]
    found = (
        TASK_ID.match(line.removeprefix(OPEN_TASK))
        for line in lines[begin:start]
        if line.startswith(OPEN_TASK)
    )
    return [match.group() for match in found if match]


def order_notes(lines: list[str], task_id: str, state: str) -> list[str]:
    """A note when a task is marked done while an earlier task is still open."""
    earlier = open_before(lines, task_id) if state == "done" else []
    if not earlier:
        return []
    return [f"Note: {', '.join(earlier)} still open before {task_id}; build tasks in order."]


def with_ledger_line(lines: list[str], entry: str) -> list[str]:
    """The lines with the ledger item `entry` added once; an identical item is not repeated."""
    line = ITEM + entry
    if line in (item.rstrip() for item in section(lines, LEDGER)):
        return lines
    return with_ledger_entry(lines, line)
