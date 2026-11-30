"""Checks that run after an agent edits a file."""

from agents_flow.hooks.edits.edit_check import check_edit
from agents_flow.hooks.events import EventKind
from agents_flow.hooks.handlers import HandlerMap

HANDLERS: HandlerMap = {
    EventKind.POST_TOOL: (check_edit,),
}
