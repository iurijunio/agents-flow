from agents_flow.hooks.events import Action, EventKind
from agents_flow.hooks.state import TOKENS_USED_KEY
from agents_flow.hooks.tracking import HANDLERS
from agents_flow.hooks.tracking.tokens import add_tokens
from tests.hooks.hook_context import make_context, make_event


def test_tokens_add_up_over_requests(tmp_path):
    context = make_context(tmp_path)
    requests = (100, 0, 50)
    for tokens in requests:
        decision = add_tokens(make_event(EventKind.MODEL_REQUEST, tmp_path, tokens=tokens), context)
        assert decision.action is Action.ALLOW
    assert context.state.get(TOKENS_USED_KEY) == sum(requests)


def test_corrupt_total_restarts_from_zero(tmp_path):
    context = make_context(tmp_path)
    context.state.set(TOKENS_USED_KEY, "x")
    tokens = 7
    add_tokens(make_event(EventKind.MODEL_REQUEST, tmp_path, tokens=tokens), context)
    assert context.state.get(TOKENS_USED_KEY) == tokens


def test_handler_is_on_model_requests():
    assert HANDLERS[EventKind.MODEL_REQUEST] == (add_tokens,)
