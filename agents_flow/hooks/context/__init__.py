"""Context hooks: work state and phase hint at session start, a ledger snapshot before compaction,
and the path rules and constitution articles of the files a tool call touches."""

from agents_flow.hooks.context.path_rules import inject_path_rules, reset_path_rules
from agents_flow.hooks.context.phase_hint import inject_phase_hint
from agents_flow.hooks.context.pre_compact import record_snapshot
from agents_flow.hooks.context.session_start import inject_work_state
from agents_flow.hooks.events import EventKind
from agents_flow.hooks.handlers import HandlerMap

HANDLERS: HandlerMap = {
    EventKind.PRE_TOOL: (inject_path_rules,),
    EventKind.POST_TOOL: (inject_path_rules,),
    EventKind.SESSION_START: (reset_path_rules, inject_phase_hint, inject_work_state),
    EventKind.PRE_COMPACT: (reset_path_rules, record_snapshot),
}
