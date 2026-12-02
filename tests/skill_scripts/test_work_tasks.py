import pytest

from agents_flow.skill_scripts import work_tasks
from agents_flow.skill_scripts.common.script_io import UsageError
from tests.skill_scripts.sample_docs import WORK

LINES = WORK.splitlines()


def test_task_span_covers_wrapped_lines() -> None:
    first, last = work_tasks.task_span(LINES, "T2")
    assert LINES[first].startswith("- [ ] T2")
    assert LINES[first + 1 : last] == ["  `b.py`."]


def test_task_id_must_match_whole_id() -> None:
    lines = ["## Tasks", "- [ ] T10 — ten.", "- [ ] T1 — one."]
    assert work_tasks.task_span(lines, "T1") == (2, 3)


def test_missing_task_raises() -> None:
    with pytest.raises(UsageError):
        work_tasks.task_span(LINES, "T7")


def test_mark_open_drops_parked_reason() -> None:
    lines = work_tasks.marked(LINES, "T3", "open")
    assert "- [ ] T3 — Blocked task" in lines


def test_park_replaces_old_reason() -> None:
    lines = work_tasks.parked(LINES, "T3", "new reason")
    assert "- [!] T3 — Blocked task — parked: new reason" in lines


def test_unpark_done_task_raises() -> None:
    with pytest.raises(UsageError):
        work_tasks.unparked(LINES, "T1")


def test_unpark_open_task_keeps_lines() -> None:
    assert work_tasks.unparked(LINES, "T2") == LINES


def test_ledger_line_added_once() -> None:
    once = work_tasks.with_ledger_line(LINES, "2026-11-27 note.")
    assert once[-1] == "- 2026-11-27 note."
    assert work_tasks.with_ledger_line(once, "2026-11-27 note.") == once


def test_listed_paths_skip_words_none_and_globs() -> None:
    lines = [
        "## Tasks",
        "- [ ] T1 Build — files: `a.py`, src/b.py — tests: none (tooling)",
        "  — done when: x — tests: src/*.py, t/test_a.py.",
    ]
    assert work_tasks.listed_paths(lines, "T1") == ["a.py", "src/b.py", "t/test_a.py"]
