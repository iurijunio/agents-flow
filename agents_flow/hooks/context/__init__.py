"""Context hooks: work state and phase hint at session start, a ledger snapshot before compaction."""

from agents_flow.hooks.context.phase_hint import inject_phase_hint
from agents_flow.hooks.context.pre_compact import record_snapshot
from agents_flow.hooks.context.session_start import inject_work_state
from agents_flow.hooks.events import EventKind
from agents_flow.hooks.handlers import HandlerMap

HANDLERS: HandlerMap = {
    EventKind.SESSION_START: (inject_phase_hint, inject_work_state),
    EventKind.PRE_COMPACT: (record_snapshot,),
}
