"""Retry limit: a shell command that failed MAX_FAILURES times in the session is blocked.

PostToolUse counts failures per normalized command and a success resets the count. When the
tool does not say whether the call failed (Codex), error text in the output counts as a failure.
"""

import hashlib
import re

from agents_flow.hooks.events import Decision, EventKind, HookEvent, ToolCall, ToolKind
from agents_flow.hooks.handlers import HandlerMap, HookContext
from agents_flow.hooks.shell_words import normalized

MAX_FAILURES = 2
FAILURES_KEY = "retry_failures"
ERROR_TEXT = re.compile(
    r"(?<!0 )(?<!no )\b(error|errors|failed|failure|traceback|exception|fatal)\b|exit (code|status) [1-9]",
    re.IGNORECASE,
)
TEXT = (
    f"This command already failed {MAX_FAILURES} times. Do not run it again."
    " Report STATUS: failed with the error output as EVIDENCE."
)


def command_key(command: str) -> str:
    """Short stable key of the normalized command."""
    return hashlib.sha256(normalized(command).encode()).hexdigest()[:16]


def failures(context: HookContext) -> dict[str, int]:
    """Failure count per command key; a corrupt value counts as none."""
    value = context.state.get(FAILURES_KEY, {})
    if not isinstance(value, dict):
        return {}
    return {key: count for key, count in value.items() if isinstance(count, int)}


def call_failed(call: ToolCall) -> bool:
    """The tool's own answer, else error text in the output."""
    return call.failed if call.failed is not None else bool(ERROR_TEXT.search(call.output))


def shell_call(event: HookEvent, kind: EventKind) -> ToolCall | None:
    """The event's shell call with a command when the event is of `kind`, else None."""
    call = event.call
    if event.kind is kind and call is not None and call.kind is ToolKind.SHELL and call.command:
        return call
    return None


def count_failure(event: HookEvent, context: HookContext) -> Decision:
    """PostToolUse handler: add a failure, or reset the count after a success."""
    call = shell_call(event, EventKind.POST_TOOL)
    if call is None:
        return Decision.allow()
    counts = failures(context)
    key = command_key(call.command)
    if call_failed(call):
        counts[key] = counts.get(key, 0) + 1
    else:
        counts.pop(key, None)
    context.state.set(FAILURES_KEY, counts)
    return Decision.allow()


def limit_retries(event: HookEvent, context: HookContext) -> Decision:
    """PreToolUse handler: block a command that reached MAX_FAILURES."""
    call = shell_call(event, EventKind.PRE_TOOL)
    if call is None:
        return Decision.allow()
    count = failures(context).get(command_key(call.command), 0)
    return Decision.block(TEXT) if count >= MAX_FAILURES else Decision.allow()


HANDLERS: HandlerMap = {
    EventKind.PRE_TOOL: (limit_retries,),
    EventKind.POST_TOOL: (count_failure,),
}
