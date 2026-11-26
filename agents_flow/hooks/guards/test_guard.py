"""Tests run only through the verifier: a test command from any other agent is blocked.

When the tool does not name the acting agent (Codex tool hooks), the call passes only if the
verifier is the only active subagent, as the `tracking` package records them.
"""

import re

from agents_flow.hooks.events import Decision, EventKind, HookEvent, ToolKind
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.state import active_subagents

VERIFIER = "verifier"
TEXT = "Tests run only through the verifier: delegate to verifier."


def is_test_command(command: str, context: HookContext) -> bool:
    """True when a config test pattern matches the command."""
    return any(re.search(pattern, command) for pattern in context.config.test_patterns)


def acting_agent(event: HookEvent, context: HookContext) -> str | None:
    """The named agent, or the verifier when it is the only active subagent, else None."""
    if event.agent is not None:
        return event.agent
    return VERIFIER if active_subagents(context.state) == (VERIFIER,) else None


def guard_tests(event: HookEvent, context: HookContext) -> Decision:
    """PreToolUse handler: block test commands outside the verifier."""
    call = event.call
    if event.kind is not EventKind.PRE_TOOL or call is None or call.kind is not ToolKind.SHELL:
        return Decision.allow()
    if not is_test_command(call.command, context) or acting_agent(event, context) == VERIFIER:
        return Decision.allow()
    return Decision.block(TEXT)
