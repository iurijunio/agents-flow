import datetime
from pathlib import Path

import pytest

from agents_flow.hooks.context import pre_compact
from agents_flow.hooks.context.pre_compact import record_snapshot, snapshot_entry, task_title
from agents_flow.hooks.events import Action, EventKind
from tests.hooks.context.work_text import write_work
from tests.hooks.hook_context import make_context, make_event

DAY = datetime.date(2026, 1, 2)


def compact(root: Path):
    return record_snapshot(make_event(EventKind.PRE_COMPACT, root), make_context(root))


def test_snapshot_is_appended_to_the_ledger(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pre_compact, "changed_files", lambda root: ("a.py", "b.py"))
    path = write_work(tmp_path)
    assert compact(tmp_path).action is Action.ALLOW
    last = path.read_text(encoding="utf-8").splitlines()[-1]
    assert "pre-compact snapshot. Changed files: a.py, b.py." in last
    assert last.endswith("Open tasks: T2 - Open task, T3 - Last task.")


def test_no_single_work_file_writes_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pre_compact, "changed_files", lambda root: ())
    first = write_work(tmp_path, "1-a.md")
    write_work(tmp_path, "2-b.md")
    before = first.read_text(encoding="utf-8")
    assert compact(tmp_path).action is Action.ALLOW
    assert first.read_text(encoding="utf-8") == before


def test_snapshot_entry_format() -> None:
    assert (
        snapshot_entry([], [], DAY)
        == "- 2026-01-02: pre-compact snapshot. Changed files: none. Open tasks: none."
    )


def test_task_title_stops_at_the_colon() -> None:
    assert task_title("T2 - Guards (session B): `guards/`") == "T2 - Guards (session B)"
