from agents_flow.hooks.checks.joined import run_joined
from agents_flow.hooks.events import Action, Decision, EventKind
from tests.hooks.hook_context import make_context, make_event


def block_a(event, context):
    return Decision.block("a")


def block_b(event, context):
    return Decision.block("b")


def inject_c(event, context):
    return Decision.inject("c")


def test_blocks_join_and_win(tmp_path):
    event = make_event(EventKind.STOP, tmp_path)
    decision = run_joined((block_a, inject_c, block_b), event, make_context(tmp_path))
    assert (decision.action, decision.text) == (Action.BLOCK, "a\n\nb")


def test_injects_join_without_block(tmp_path):
    event = make_event(EventKind.STOP, tmp_path)
    decision = run_joined((inject_c, inject_c), event, make_context(tmp_path))
    assert (decision.action, decision.text) == (Action.INJECT, "c\n\nc")
