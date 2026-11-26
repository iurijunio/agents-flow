from pathlib import Path

import pytest

from agents_flow.hooks.checks import junk
from agents_flow.hooks.checks.junk import check_junk, is_junk
from agents_flow.hooks.events import Action, EventKind
from tests.hooks.hook_context import make_context, make_event


@pytest.mark.parametrize(
    "path", ["a.tmp", "x/b.BAK", "c.orig", "scratch.py", "debug_out.txt", "my-debug.log"]
)
def test_junk_names(path: str) -> None:
    assert is_junk(path)


@pytest.mark.parametrize("path", ["main.py", "debugger.py", "docs/scratchpad.md", "tmp/readme.md"])
def test_regular_names(path: str) -> None:
    assert not is_junk(path)


def test_new_junk_is_rejected_once(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(junk, "untracked_files", lambda root: ("a.tmp", "main.py"))
    context = make_context(tmp_path)
    event = make_event(EventKind.STOP, tmp_path)
    first = check_junk(event, context)
    assert first.action is Action.BLOCK
    assert "a.tmp" in first.text
    assert "main.py" not in first.text
    assert check_junk(event, context).action is Action.ALLOW


def test_new_junk_after_a_pass_is_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    context = make_context(tmp_path)
    event = make_event(EventKind.STOP, tmp_path)
    monkeypatch.setattr(junk, "untracked_files", lambda root: ("a.tmp",))
    check_junk(event, context)
    monkeypatch.setattr(junk, "untracked_files", lambda root: ("a.tmp", "b.bak"))
    decision = check_junk(event, context)
    assert decision.action is Action.BLOCK
    assert "b.bak" in decision.text
    assert "a.tmp" not in decision.text


def test_no_junk_passes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(junk, "untracked_files", lambda root: ())
    assert check_junk(make_event(EventKind.STOP, tmp_path), make_context(tmp_path)).action is Action.ALLOW
