from pathlib import Path

from agents_flow.hooks.context.work_file import (
    active_work_files,
    goal,
    last_ledger_entry,
    open_tasks,
    section,
    with_ledger_entry,
)
from tests.hooks.context.work_text import WORK, write_work

LINES = WORK.splitlines()


def test_active_work_files_are_sorted(tmp_path: Path) -> None:
    write_work(tmp_path, "b.md")
    write_work(tmp_path, "a.md")
    assert [path.name for path in active_work_files(tmp_path)] == ["a.md", "b.md"]


def test_missing_folder_gives_no_files(tmp_path: Path) -> None:
    assert active_work_files(tmp_path) == []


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
