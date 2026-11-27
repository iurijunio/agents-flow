from agents_flow.formats.work_file import (
    goal,
    is_autonomous,
    last_ledger_entry,
    open_tasks,
    parked_tasks,
    section,
    with_ledger_entry,
)
from tests.formats.work_text import D3_WORK, WORK

LINES = WORK.splitlines()


def test_goal_is_one_line() -> None:
    assert goal(LINES) == "Ship the sample feature."


def test_open_tasks_join_continuation_lines() -> None:
    assert open_tasks(LINES) == ["T2 - Open task: `a.py`, `b.py`.", "T3 - Last task"]


def test_last_ledger_entry() -> None:
    assert last_ledger_entry(LINES) == "2026-11-26 10:30: second entry, see a.py:12:30."


def test_missing_section_is_empty() -> None:
    assert section(LINES, "Spec") == []
    assert last_ledger_entry(["# x"]) == ""


def test_entry_goes_after_the_last_ledger_line() -> None:
    lines = [*LINES[:-2], "", "## After", "text"]
    updated = with_ledger_entry(lines, "- new")
    assert updated[updated.index("- new") - 1] == "- 2026-11-25: first entry."
    assert updated[-2:] == ["## After", "text"]


def test_missing_ledger_is_created() -> None:
    assert with_ledger_entry(["# x"], "- new") == ["# x", "", "## Ledger", "- new"]


def test_parked_tasks_are_not_open_and_mode_is_read() -> None:
    lines = D3_WORK.splitlines()
    assert open_tasks(lines) == ["T2 - Open task."]
    assert parked_tasks(lines) == ["T3 - Blocked task — parked: needs a D2 decision."]
    assert is_autonomous(lines)
    assert goal(lines) == "Ship the valid sample."


def test_without_mode_line_the_run_is_not_autonomous() -> None:
    assert not is_autonomous(LINES)
