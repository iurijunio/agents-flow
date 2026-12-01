"""Claude Code command hooks: payload to neutral event, decision to hook output.

Source: https://code.claude.com/docs/en/hooks (see "Hook capabilities" in docs/design.md).
"""

from agents_flow.hooks.adapters.command_hooks import (
    deny,
    inject,
    parse_event,
    render_json,
    rewrite_input,
    specific,
    top_block,
)
from agents_flow.hooks.adapters.contract import Adapter, HookOutput, mapping, response_text, text
from agents_flow.hooks.events import Action, Decision, EventKind, HookEvent, ToolCall, ToolKind

TOOL_KINDS = {
    "Bash": ToolKind.SHELL,
    "PowerShell": ToolKind.SHELL,
    "Read": ToolKind.READ,
    "Edit": ToolKind.EDIT,
    "Write": ToolKind.EDIT,
    "Grep": ToolKind.SEARCH,
    "Glob": ToolKind.SEARCH,
    "Agent": ToolKind.SUBAGENT,
    "Skill": ToolKind.SKILL,
}
PATH_FIELDS = ("file_path", "path")
RANGE_FIELDS = ("offset", "limit")
SUPPORTED = {
    EventKind.PRE_TOOL: frozenset({Action.BLOCK, Action.ASK, Action.INJECT, Action.REWRITE}),
    EventKind.POST_TOOL: frozenset({Action.BLOCK, Action.INJECT, Action.REPLACE_OUTPUT}),
    EventKind.STOP: frozenset({Action.BLOCK, Action.INJECT}),
    EventKind.SUBAGENT_START: frozenset(),
    EventKind.SUBAGENT_STOP: frozenset({Action.BLOCK, Action.INJECT}),
    EventKind.SESSION_START: frozenset({Action.INJECT}),
    EventKind.PRE_COMPACT: frozenset({Action.BLOCK, Action.INJECT}),
    EventKind.PROMPT: frozenset({Action.BLOCK, Action.INJECT}),
}


def parse_call(payload: dict) -> ToolCall:
    """Read the tool name, input and (after the call) response. A failed call responds with a string."""
    name = text(payload, "tool_name")
    tool_input = mapping(payload, "tool_input")
    response = payload.get("tool_response")
    return ToolCall(
        kind=TOOL_KINDS.get(name, ToolKind.OTHER),
        name=name,
        command=text(tool_input, "command"),
        paths=tuple(text(tool_input, key) for key in PATH_FIELDS if text(tool_input, key)),
        ranged=any(key in tool_input for key in RANGE_FIELDS),
        prompt=text(tool_input, "prompt"),
        subagent=text(tool_input, "subagent_type"),
        skill=text(tool_input, "skill"),
        output=response_text(response),
        failed=isinstance(response, str) if "tool_response" in payload else None,
        content=text(tool_input, "content"),
        old_text=text(tool_input, "old_string"),
        new_text=text(tool_input, "new_string"),
    )


def acting_agent(payload: dict, kind: EventKind) -> str:
    """`agent_type` is set inside a subagent; its absence means the main agent."""
    return text(payload, "agent_type")


def parse(payload: dict) -> HookEvent | None:
    """Neutral event, or None for an event the kit does not handle."""
    return parse_event(payload, parse_call, acting_agent)


def replaced_output(payload: dict, new_text: str) -> object:
    """New tool output in the shape of the old one: keep the object, swap stdout and stderr."""
    response = payload.get("tool_response")
    if isinstance(response, dict) and "stdout" in response:
        return {**response, "stdout": new_text, "stderr": ""}
    return new_text


def output_body(event: HookEvent, decision: Decision, payload: dict) -> dict:
    """Output JSON for a decision the event supports."""
    kind = event.kind
    match decision.action:
        case Action.BLOCK if kind is EventKind.PRE_TOOL:
            return deny(decision.text)
        case Action.BLOCK:
            return top_block(decision.text)
        case Action.ASK:
            return specific(kind, permissionDecision="ask", permissionDecisionReason=decision.text)
        case Action.REWRITE:
            return rewrite_input(payload, decision.command)
        case Action.REPLACE_OUTPUT:
            return specific(kind, updatedToolOutput=replaced_output(payload, decision.text))
        case _:
            return inject(kind, decision.text)


def render(event: HookEvent, decision: Decision, payload: dict) -> HookOutput:
    """Hook stdout for the decision. PreCompact takes injected text as plain stdout."""
    if decision.action is Action.INJECT and event.kind is EventKind.PRE_COMPACT:
        return HookOutput(decision.text)
    return render_json(event, decision, payload, output_body)


ADAPTER = Adapter(parse=parse, render=render, supported=SUPPORTED)
