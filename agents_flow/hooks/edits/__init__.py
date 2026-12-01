"""Checks that run after an agent edits a file, and before a write lands."""

from agents_flow.hooks.edits.edit_check import check_edit
from agents_flow.hooks.edits.precheck import check_write
from agents_flow.hooks.events import EventKind
from agents_flow.hooks.handlers import HandlerMap

HANDLERS: HandlerMap = {
    EventKind.PRE_TOOL: (check_write,),
    EventKind.POST_TOOL: (check_edit,),
}
