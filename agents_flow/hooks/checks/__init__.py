"""Checks: retry limit, subagent envelope, turn end (response size, junk files) and session size."""

from agents_flow.hooks.checks import retry_limit
from agents_flow.hooks.checks.envelope import check_envelope
from agents_flow.hooks.checks.session_size import check_session_size
from agents_flow.hooks.checks.turn_end import check_turn_end
from agents_flow.hooks.events import EventKind
from agents_flow.hooks.handlers import HandlerMap, merge_maps

HANDLERS: HandlerMap = merge_maps(
    retry_limit.HANDLERS,
    {
        EventKind.SUBAGENT_STOP: (check_envelope,),
        EventKind.STOP: (check_turn_end,),
        EventKind.PROMPT: (check_session_size,),
    },
)
