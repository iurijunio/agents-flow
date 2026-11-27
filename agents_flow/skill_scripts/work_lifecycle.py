"""Start and end of a work file: the D3 skeleton and the `docs/history.md` line on close."""

import re

from agents_flow.hooks.context.work_file import ITEM, goal, open_tasks, parked_tasks
from agents_flow.skill_scripts.common.errors import UsageError

NAME_PART = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
TITLE_PREFIX = "# "
HISTORY_HEADER = [
    "# History",
    "",
    "One line per finished stage: date, stage, result, then the commit or the work file name.",
    "",
]
SUMMARY_CAP = 200
TASK_QUOTE_CAP = 80
SKELETON = """# {title}

## Goal
<one paragraph: what is true when this work is done>

## Decisions
- <decision, with the article ids it touches>

## Spec
```gherkin
Feature: <feature>
  Scenario: <scenario>
    Given <state>
    When <action>
    Then <result>
```

## Plan
- <step>

## Tasks
- [ ] T1 — <task>: <files>.
  — done when: <check>.

## Ledger
- {date} created.
"""


def work_file_name(work_id: str, slug: str) -> str:
    """`<id>-<slug>.md`; UsageError when a part is not lowercase words joined by hyphens."""
    for label, value in (("id", work_id), ("slug", slug)):
        if not NAME_PART.fullmatch(value):
            raise UsageError(f"{label} '{value}' must be lowercase letters, digits and single hyphens")
    return f"{work_id}-{slug}.md"


def skeleton(work_id: str, slug: str, date: str) -> list[str]:
    """The lines of a new work file in the D3 format, with placeholders for the planner."""
    title = f"{work_id} — {slug.replace('-', ' ')}"
    return SKELETON.format(title=title, date=date).splitlines()


def close_faults(lines: list[str]) -> list[str]:
    """Why the work file may not close: open or parked tasks."""
    faults = [
        f"Task still open: {task[:TASK_QUOTE_CAP]} (finish it, then run mark done)."
        for task in open_tasks(lines)
    ]
    faults += [
        f"Task parked: {task[:TASK_QUOTE_CAP]} (ask the user, then unpark)." for task in parked_tasks(lines)
    ]
    return faults


def title(lines: list[str]) -> str:
    """The `# ` heading of the work file without the hashes."""
    headings = [line.removeprefix(TITLE_PREFIX).strip() for line in lines if line.startswith(TITLE_PREFIX)]
    return headings[0] if headings else ""


def history_line(lines: list[str], date: str, name: str, summary: str | None) -> str:
    """One history item: date, title, summary (or the goal), then the work file name.

    A summary over the cap is a UsageError; a goal over the cap is cut at a word boundary.
    """
    text = " ".join((summary or goal(lines)).split())
    if summary and len(text) > SUMMARY_CAP:
        raise UsageError(f"summary has {len(text)} characters; write at most {SUMMARY_CAP}")
    if len(text) > SUMMARY_CAP:
        text = text[: SUMMARY_CAP + 1].rsplit(" ", 1)[0]
    return f"{ITEM}{date} — {title(lines)}: {text.rstrip(' .')} — {name}"


def with_history_line(history: list[str], line: str, name: str) -> list[str]:
    """The history lines with `line` added; unchanged when a line already ends with `name`."""
    if any(entry.startswith(ITEM) and entry.rstrip().endswith(name) for entry in history):
        return history
    if not history:
        return [*HISTORY_HEADER, line]
    base = list(history)
    while base and not base[-1].strip():
        base.pop()
    return [*base, line]
