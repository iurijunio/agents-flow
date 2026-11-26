from agents_flow.hooks.events import EventKind
from agents_flow.hooks.output import HANDLERS
from agents_flow.hooks.output.filter import filter_output
from agents_flow.hooks.output.search_cap import cap_search


def test_handlers_run_after_tool_calls() -> None:
    assert HANDLERS[EventKind.POST_TOOL] == (filter_output, cap_search)
