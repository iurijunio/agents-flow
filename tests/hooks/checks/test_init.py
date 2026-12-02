from agents_flow.hooks.checks import HANDLERS, retry_limit
from agents_flow.hooks.checks.doc_format_check import check_doc_format
from agents_flow.hooks.checks.quality_subagent import record_changed
from agents_flow.hooks.checks.session_size import check_session_size
from agents_flow.hooks.checks.subagent_return import check_subagent_return
from agents_flow.hooks.checks.turn_end import check_turn_end
from agents_flow.hooks.events import EventKind


def test_handlers_cover_their_events() -> None:
    assert check_subagent_return in HANDLERS[EventKind.SUBAGENT_STOP]
    assert record_changed in HANDLERS[EventKind.SUBAGENT_START]
    assert check_turn_end in HANDLERS[EventKind.STOP]
    assert check_session_size in HANDLERS[EventKind.PROMPT]
    assert check_doc_format in HANDLERS[EventKind.POST_TOOL]


def test_retry_limit_handlers_are_included() -> None:
    for kind, handlers in retry_limit.HANDLERS.items():
        assert set(handlers) <= set(HANDLERS[kind])
