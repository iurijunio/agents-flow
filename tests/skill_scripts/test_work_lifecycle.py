import pytest

from agents_flow.skill_scripts import work_lifecycle
from agents_flow.skill_scripts.common.script_io import UsageError
from tests.skill_scripts.sample_docs import WORK

LINES = WORK.splitlines()


def test_work_file_name_rejects_bad_parts() -> None:
    assert work_lifecycle.work_file_name("12", "add-login") == "12-add-login.md"
    for work_id, slug in (("12", "Add"), ("1/2", "x"), ("12", "a--b")):
        with pytest.raises(UsageError):
            work_lifecycle.work_file_name(work_id, slug)


def test_close_faults_name_open_and_parked_tasks() -> None:
    faults = work_lifecycle.close_faults(LINES)
    assert faults == [
        "Task still open: T2 — Open task: `a.py`, `b.py`. (finish it, then run mark done).",
        "Task parked: T3 — Blocked task — parked: needs a D2 decision. (ask the user, then unpark).",
    ]


def test_history_line_uses_goal_without_summary() -> None:
    line = work_lifecycle.history_line(LINES, "2026-11-27", "9-sample.md", None)
    assert line == "- 2026-11-27 — Stage 9 — sample: Ship the sample feature — 9-sample.md"


def test_history_line_is_added_once() -> None:
    line = "- 2026-11-27 — X: y — 9-sample.md"
    history = ["# History", "", "- old — a.md", ""]
    added = work_lifecycle.with_history_line(history, line, "9-sample.md")
    assert added == ["# History", "", "- old — a.md", line]
    assert work_lifecycle.with_history_line(added, line, "9-sample.md") == added


def test_new_history_gets_header() -> None:
    added = work_lifecycle.with_history_line([], "- line — a.md", "a.md")
    assert added[0] == "# History"
    assert added[-1] == "- line — a.md"


def test_history_line_refuses_a_long_summary() -> None:
    with pytest.raises(UsageError):
        work_lifecycle.history_line(LINES, "2026-11-27", "9-sample.md", "word " * 60)


def test_history_line_cuts_a_long_goal_at_a_word() -> None:
    lines = ["# 9 — sample", "## Goal", "alpha " * 60]
    line = work_lifecycle.history_line(lines, "2026-11-27", "9-sample.md", None)
    assert line.endswith("alpha — 9-sample.md")
