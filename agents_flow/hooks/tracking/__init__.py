"""Hooks that only record session facts other hooks read; they always allow."""

from agents_flow.hooks.events import EventKind
from agents_flow.hooks.handlers import HandlerMap
from agents_flow.hooks.tracking.autonomous_run import record_request
from agents_flow.hooks.tracking.subagents import record_start, record_stop
from agents_flow.hooks.tracking.tokens import add_tokens

HANDLERS: HandlerMap = {
    EventKind.SUBAGENT_START: (record_start,),
    EventKind.SUBAGENT_STOP: (record_stop,),
    EventKind.MODEL_REQUEST: (add_tokens,),
    EventKind.PROMPT: (record_request,),
    EventKind.PRE_TOOL: (record_request,),
}
