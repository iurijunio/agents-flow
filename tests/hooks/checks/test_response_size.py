from pathlib import Path

from agents_flow.config.model import DEFAULT_RESPONSE_CHAR_CAP as RESPONSE_CHAR_CAP
from agents_flow.config.model import Config
from agents_flow.hooks.checks.response_size import check_response_size
from agents_flow.hooks.events import Action, EventKind
from tests.hooks.hook_context import make_context, make_event

LONG = "x" * (RESPONSE_CHAR_CAP + 1)


def test_short_message_passes(tmp_path: Path) -> None:
    event = make_event(EventKind.STOP, tmp_path, text="Done.")
    assert check_response_size(event, make_context(tmp_path)).action is Action.ALLOW


def test_long_message_is_rejected_once(tmp_path: Path) -> None:
    context = make_context(tmp_path)
    event = make_event(EventKind.STOP, tmp_path, text=LONG)
    first = check_response_size(event, context)
    assert first.action is Action.BLOCK
    assert str(RESPONSE_CHAR_CAP) in first.text
    assert check_response_size(event, context).action is Action.ALLOW


def test_repeated_stop_passes(tmp_path: Path) -> None:
    event = make_event(EventKind.STOP, tmp_path, text=LONG, repeated=True)
    assert check_response_size(event, make_context(tmp_path)).action is Action.ALLOW


def test_flag_clears_after_a_short_message(tmp_path: Path) -> None:
    context = make_context(tmp_path)
    long_stop = make_event(EventKind.STOP, tmp_path, text=LONG)
    check_response_size(long_stop, context)
    check_response_size(make_event(EventKind.STOP, tmp_path, text="Done."), context)
    assert check_response_size(long_stop, context).action is Action.BLOCK


def test_cap_comes_from_the_config(tmp_path: Path) -> None:
    event = make_event(EventKind.STOP, tmp_path, text="x" * 11)
    assert (
        check_response_size(event, make_context(tmp_path, Config(response_char_cap=10))).action
        is Action.BLOCK
    )
