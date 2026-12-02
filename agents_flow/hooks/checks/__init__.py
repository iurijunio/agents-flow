"""Checks: retry limit, subagent return (envelope, quality gate), turn end (response size, junk files,
quality gate, autonomous run), session size and the work file and product doc format."""

from agents_flow.hooks.checks import retry_limit
from agents_flow.hooks.checks.doc_format_check import check_doc_format
from agents_flow.hooks.checks.quality_subagent import record_changed
from agents_flow.hooks.checks.session_size import check_session_size
from agents_flow.hooks.checks.subagent_return import check_subagent_return
from agents_flow.hooks.checks.turn_end import check_turn_end
from agents_flow.hooks.events import EventKind
from agents_flow.hooks.handlers import HandlerMap, merge_maps

HANDLERS: HandlerMap = merge_maps(
    retry_limit.HANDLERS,
    {
        EventKind.SUBAGENT_START: (record_changed,),
        EventKind.SUBAGENT_STOP: (check_subagent_return,),
        EventKind.STOP: (check_turn_end,),
        EventKind.PROMPT: (check_session_size,),
        EventKind.POST_TOOL: (check_doc_format,),
    },
)
