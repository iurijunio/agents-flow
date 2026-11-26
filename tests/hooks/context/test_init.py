from agents_flow.hooks.context import HANDLERS
from agents_flow.hooks.context.phase_hint import inject_phase_hint
from agents_flow.hooks.context.pre_compact import record_snapshot
from agents_flow.hooks.context.session_start import inject_work_state
from agents_flow.hooks.events import EventKind


def test_handlers_cover_their_events() -> None:
    assert HANDLERS[EventKind.SESSION_START] == (inject_phase_hint, inject_work_state)
    assert HANDLERS[EventKind.PRE_COMPACT] == (record_snapshot,)
