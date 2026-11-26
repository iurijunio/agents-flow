from pathlib import Path

import pytest

from agents_flow.config.model import DEFAULT_RESPONSE_CHAR_CAP as RESPONSE_CHAR_CAP
from agents_flow.hooks.checks import junk
from agents_flow.hooks.checks.turn_end import check_turn_end
from agents_flow.hooks.events import Action, EventKind
from tests.hooks.hook_context import make_context, make_event


def test_both_rejections_are_joined(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(junk, "untracked_files", lambda root: ("a.tmp",))
    event = make_event(EventKind.STOP, tmp_path, text="x" * (RESPONSE_CHAR_CAP + 1))
    decision = check_turn_end(event, make_context(tmp_path))
    assert decision.action is Action.BLOCK
    assert "Final message rejected" in decision.text
    assert "a.tmp" in decision.text


def test_clean_turn_end_passes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(junk, "untracked_files", lambda root: ())
    event = make_event(EventKind.STOP, tmp_path, text="Done.")
    assert check_turn_end(event, make_context(tmp_path)).action is Action.ALLOW
