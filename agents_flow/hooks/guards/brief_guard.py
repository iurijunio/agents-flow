"""Delegation brief guard: a subagent call whose brief lacks a required field is blocked.

The fields come from the delegation brief in `kit/AGENTS.md`. Codex `spawn_agent` input is not
documented; its adapter reads `prompt` or `message`, and an empty brief skips the check.
"""

import re

from agents_flow.hooks.events import Decision, EventKind, HookEvent, ToolKind
from agents_flow.hooks.handlers import HookContext

FIELDS = ("Goal", "Scope", "Done when", "Return")
LABEL = r"^[\s>*#-]*\**{name}\**\s*:"
TEXT = "Delegation brief lacks: {missing}. Add each as a '<Field>:' line, as in the brief format."


def missing_fields(brief: str) -> list[str]:
    """Required fields with no `Field:` line in the brief, in format order."""
    return [
        name
        for name in FIELDS
        if not re.search(LABEL.format(name=re.escape(name)), brief, re.IGNORECASE | re.MULTILINE)
    ]


def guard_brief(event: HookEvent, context: HookContext) -> Decision:
    """PreToolUse handler: block a subagent call with an incomplete brief."""
    call = event.call
    if event.kind is not EventKind.PRE_TOOL or call is None or call.kind is not ToolKind.SUBAGENT:
        return Decision.allow()
    if not call.prompt.strip():
        return Decision.allow()
    missing = missing_fields(call.prompt)
    return Decision.block(TEXT.format(missing=", ".join(missing))) if missing else Decision.allow()
