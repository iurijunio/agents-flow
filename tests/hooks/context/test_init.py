from agents_flow.hooks.context import HANDLERS
from agents_flow.hooks.context.path_rules import inject_path_rules, reset_path_rules
from agents_flow.hooks.context.phase_hint import inject_phase_hint
from agents_flow.hooks.context.pre_compact import record_snapshot
from agents_flow.hooks.context.session_start import inject_work_state
from agents_flow.hooks.events import EventKind


def test_handlers_cover_their_events() -> None:
    assert HANDLERS[EventKind.PRE_TOOL] == (inject_path_rules,)
    assert HANDLERS[EventKind.POST_TOOL] == (inject_path_rules,)
    assert HANDLERS[EventKind.SESSION_START] == (reset_path_rules, inject_phase_hint, inject_work_state)
    assert HANDLERS[EventKind.PRE_COMPACT] == (reset_path_rules, record_snapshot)
