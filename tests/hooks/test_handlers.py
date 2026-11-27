from pathlib import Path

from agents_flow.config.model import Config
from agents_flow.hooks.events import Action, Decision, EventKind
from agents_flow.hooks.handlers import HookContext, combine, dispatch, merge_maps, remember_delivered
from agents_flow.hooks.state import SessionState


def context(tmp_path: Path) -> HookContext:
    return HookContext(tmp_path, Config(), SessionState(tmp_path / "s.json", {}))


def note(event, ctx):
    return Decision.inject("note")


def block(event, ctx):
    return Decision.block("stop")


def broken(event, ctx):
    raise RuntimeError("bug")


def test_most_severe_decision_wins(tmp_path, shell_event):
    handlers = {EventKind.PRE_TOOL: (note, block, note)}
    assert dispatch(shell_event(), context(tmp_path), handlers) == Decision.block("stop")


def test_injects_join_in_order():
    assert combine([Decision.inject("a"), Decision.allow(), Decision.inject("b")]) == Decision.inject(
        "a\n\nb"
    )


def test_no_handler_allows(tmp_path, shell_event):
    assert dispatch(shell_event(), context(tmp_path), {}).action is Action.ALLOW


def test_broken_handler_allows_and_logs(tmp_path, shell_event, caplog):
    decision = dispatch(shell_event(), context(tmp_path), {EventKind.PRE_TOOL: (broken, note)})
    assert decision == Decision.inject("note")
    assert "handler broken failed" in caplog.text


def test_merge_maps_keeps_map_order():
    joined = merge_maps({EventKind.STOP: (note,)}, {EventKind.STOP: (block,), EventKind.PROMPT: (note,)})
    assert joined == {EventKind.STOP: (note, block), EventKind.PROMPT: (note,)}


def test_combine_joins_remember_pairs_of_injects():
    decisions = [Decision.inject("a", (("x", 1),)), Decision.inject("b", (("y", 2),))]
    assert combine(decisions).remember == (("x", 1), ("y", 2))


def test_remember_is_dropped_when_a_stronger_decision_wins():
    assert combine([Decision.inject("a", (("x", 1),)), Decision.block("no")]).remember == ()


def test_remember_delivered_sets_state_only_for_inject(tmp_path):
    state = SessionState.load(tmp_path, "s1")
    remember_delivered(Decision(Action.ALLOW, remember=(("x", 1),)), state)
    assert state.get("x") is None
    remember_delivered(Decision.inject("a", (("x", 1),)), state)
    assert state.get("x") == 1
