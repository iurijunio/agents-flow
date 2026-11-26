"""Output hooks: the long shell output filter and the search output cap."""

from agents_flow.hooks.events import EventKind
from agents_flow.hooks.handlers import HandlerMap
from agents_flow.hooks.output.filter import filter_output
from agents_flow.hooks.output.search_cap import cap_search

HANDLERS: HandlerMap = {EventKind.POST_TOOL: (filter_output, cap_search)}
