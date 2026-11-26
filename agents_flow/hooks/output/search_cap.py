"""PostToolUse cap for search output: the first `Config.search_line_cap` lines and the total."""

from agents_flow.hooks.events import Decision, HookEvent, ToolCall, ToolKind
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.output.rules import is_search_command


def is_search(call: ToolCall) -> bool:
    """A search tool call, or a shell command that searches."""
    return call.kind is ToolKind.SEARCH or (call.kind is ToolKind.SHELL and is_search_command(call.command))


def cap_search(event: HookEvent, context: HookContext) -> Decision:
    """Replace search output over the search line cap with its first lines and the count."""
    call = event.call
    if call is None or not is_search(call):
        return Decision.allow()
    lines = call.output.splitlines()
    cap = context.config.search_line_cap
    if len(lines) <= cap:
        return Decision.allow()
    footer = (
        f"[agents-flow] Search output capped: {cap} of {len(lines)} lines shown."
        " Narrow the pattern or the path, or ask for a count."
    )
    return Decision.replace_output("\n".join([*lines[:cap], footer]))
