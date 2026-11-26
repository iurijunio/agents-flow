from pathlib import Path

from agents_flow.hooks.context.session_start import RESUME_AUTONOMOUS, inject_work_state, without_timestamps
from agents_flow.hooks.events import Action, EventKind
from tests.hooks.context.work_text import D3_WORK, write_work
from tests.hooks.hook_context import make_context, make_event


def start(root: Path):
    return inject_work_state(make_event(EventKind.SESSION_START, root), make_context(root))


def test_single_work_file_is_injected_without_timestamps(tmp_path: Path) -> None:
    write_work(tmp_path)
    decision = start(tmp_path)
    assert decision.action is Action.INJECT
    assert decision.text.splitlines() == [
        "Active work file: docs/work/9-sample.md. Read it before you continue.",
        "Goal: Ship the sample feature.",
        "Open tasks (2):",
        "- T2 - Open task: `a.py`, `b.py`.",
        "- T3 - Last task",
        "Last ledger entry: second entry, see a.py:12:30.",
    ]


def test_no_work_file_passes(tmp_path: Path) -> None:
    assert start(tmp_path).action is Action.ALLOW


def test_several_work_files_ask_which_one(tmp_path: Path) -> None:
    write_work(tmp_path, "1-a.md")
    write_work(tmp_path, "2-b.md")
    decision = start(tmp_path)
    assert decision.action is Action.INJECT
    assert "docs/work/1-a.md, docs/work/2-b.md" in decision.text


def test_without_timestamps_keeps_file_lines() -> None:
    assert without_timestamps("2026-01-02T03:04:05Z: run a.py:10:20 at 9:15") == "run a.py:10:20 at"


def test_summary_lists_mode_and_parked_tasks(tmp_path: Path) -> None:
    write_work(tmp_path, text=D3_WORK)
    lines = start(tmp_path).text.splitlines()
    assert lines[2:7] == [
        RESUME_AUTONOMOUS,
        "Open tasks (1):",
        "- T2 - Open task.",
        "Parked tasks (1):",
        "- T3 - Blocked task — parked: needs a D2 decision.",
    ]
