from datetime import date
from pathlib import Path

import pytest

from agents_flow.formats.work_format import work_file_faults
from agents_flow.skill_scripts import work
from agents_flow.skill_scripts.common.script_io import EXIT_USAGE
from tests.skill_scripts.sample_docs import WORK, write_doc, write_work

ALL_DONE = WORK.replace("- [ ] T2", "- [x] T2").replace(
    "- [!] T3 — Blocked task — parked: needs a D2 decision.", "- [x] T3 — Blocked task."
)

STATUS_LINE_CAP = 6


def run(root: Path, *argv: str) -> int:
    return work.main(list(argv), root)


def test_status_shows_mode_next_and_parked_task(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_work(tmp_path)
    assert run(tmp_path, "status") == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) <= STATUS_LINE_CAP
    assert "Mode: autonomous" in lines
    assert lines[2].startswith("Next task: T2")
    assert "T3" in lines[3] and lines[3].startswith("Parked:")


def test_status_without_work_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(tmp_path, "status") == 0
    assert "No active work file" in capsys.readouterr().out


def test_mark_twice_adds_one_ledger_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = write_work(tmp_path)
    assert run(tmp_path, "mark", "T2", "done", "--ledger", "T2 done, tests pass") == 0
    first = path.read_text(encoding="utf-8")
    assert run(tmp_path, "mark", "T2", "done", "--ledger", "T2 done, tests pass") == 0
    text = path.read_text(encoding="utf-8")
    assert text == first
    assert "- [x] T2 — Open task: `a.py`,\n  `b.py`." in text
    assert text.count("T2 done, tests pass") == 1
    assert f"- {date.today().isoformat()} T2 done, tests pass" in text
    assert work_file_faults(text.splitlines()) == []
    assert capsys.readouterr().out.splitlines() == ["OK", "OK"]


def test_mark_after_an_open_task_prints_a_note(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = write_work(tmp_path)
    assert run(tmp_path, "mark", "T3", "done") == 0
    assert "- [x] T3" in path.read_text(encoding="utf-8")
    assert capsys.readouterr().out.splitlines() == [
        "OK",
        "Note: T2 still open before T3; build tasks in order.",
    ]
    assert run(tmp_path, "mark", "T2", "open") == 0
    assert capsys.readouterr().out.splitlines() == ["OK"]


def test_done_needs_the_listed_files(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = write_work(tmp_path, text=WORK.replace("Open task: `a.py`,", "Open task — files: `a.py`,"))
    assert run(tmp_path, "mark", "T2", "done") == 1
    assert capsys.readouterr().out.splitlines() == [
        "T2: listed file a.py is missing (build it, fix the task, or pass --missing-ok).",
        "T2: listed file b.py is missing (build it, fix the task, or pass --missing-ok).",
    ]
    assert "- [ ] T2" in path.read_text(encoding="utf-8")
    (tmp_path / "a.py").write_text("", encoding="utf-8")
    (tmp_path / "b.py").write_text("", encoding="utf-8")
    assert run(tmp_path, "mark", "T2", "done") == 0
    assert run(tmp_path, "mark", "T2", "open") == 0
    (tmp_path / "b.py").unlink()
    assert run(tmp_path, "mark", "T2", "done", "--missing-ok") == 0


def test_park_and_unpark(tmp_path: Path) -> None:
    path = write_work(tmp_path)
    assert run(tmp_path, "park", "T2", "needs", "a", "choice") == 0
    text = path.read_text(encoding="utf-8")
    assert "- [!] T2 — Open task: `a.py`,\n  `b.py`. — parked: needs a choice" in text
    assert work_file_faults(text.splitlines()) == []
    assert run(tmp_path, "unpark", "T3") == 0
    assert "- [ ] T3 — Blocked task\n" in path.read_text(encoding="utf-8")


def test_unknown_task_is_usage_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_work(tmp_path)
    assert run(tmp_path, "mark", "T9", "done") == EXIT_USAGE
    assert "T9" in capsys.readouterr().err


def test_bad_task_id_and_help(tmp_path: Path) -> None:
    assert run(tmp_path, "mark", "X2", "done") == EXIT_USAGE
    assert run(tmp_path, "--help") == 0


def test_check_lists_faults(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_work(tmp_path, WORK.replace("## Ledger\n- 2026-11-26 created.\n", "## Ledger\n"))
    assert run(tmp_path, "check") == 1
    assert capsys.readouterr().out == "docs/work/9-sample.md: The Ledger section has no entry.\n"


def test_two_work_files_need_file_option(tmp_path: Path) -> None:
    write_work(tmp_path)
    write_work(tmp_path, name="10-other.md")
    assert run(tmp_path, "check") == EXIT_USAGE
    assert run(tmp_path, "--file", "docs/work/9-sample.md", "check") == 0


def test_new_writes_a_valid_skeleton(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(tmp_path, "new", "stage-5", "next-thing") == 0
    path = tmp_path / "docs" / "work" / "stage-5-next-thing.md"
    assert work_file_faults(path.read_text(encoding="utf-8").splitlines()) == []
    assert run(tmp_path, "new", "stage-5", "next-thing") == 1
    assert run(tmp_path, "new", "Stage 5", "x") == EXIT_USAGE
    assert capsys.readouterr().out.splitlines()[0] == "OK docs/work/stage-5-next-thing.md"


def test_close_adds_history_line_and_deletes(tmp_path: Path) -> None:
    path = write_work(tmp_path, ALL_DONE)
    history = write_doc(tmp_path, "docs/history.md", "# History\n\n- 2026-01-01 — Old — a.md\n")
    assert run(tmp_path, "close", "--summary", "sample shipped") == 0
    lines = history.read_text(encoding="utf-8").splitlines()
    assert lines[-1].endswith("— 9-sample.md")
    assert "Stage 9 — sample: sample shipped" in lines[-1]
    assert not path.exists()


def test_close_refuses_open_tasks(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = write_work(tmp_path)
    assert run(tmp_path, "close") == 1
    out = capsys.readouterr().out
    assert "T2" in out and "T3" in out
    assert path.exists()
    assert not (tmp_path / "docs" / "history.md").exists()
