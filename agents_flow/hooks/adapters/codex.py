"""Codex command hooks (`hooks.json`): payload to neutral event, decision to hook output.

Source: https://learn.chatgpt.com/docs/hooks (see "Hook capabilities" in docs/design.md).
Codex tool hooks do not name the acting agent, so `agent` is None on tool events; the
`tracking` hook package records the active subagents from SubagentStart and SubagentStop.
`SUPPORTED` lists every event the installer wires; SubagentStart and PostModelRequest only record
state, so they support no action.
"""

from agents_flow.hooks.adapters.command_hooks import (
    TOOL_EVENTS,
    deny,
    inject,
    parse_event,
    render_json,
    rewrite_input,
    top_block,
)
from agents_flow.hooks.adapters.contract import Adapter, HookOutput, mapping, response_text, text
from agents_flow.hooks.adapters.patch_text import is_patch_command, patch_deletes, patch_paths
from agents_flow.hooks.events import MAIN_AGENT, Action, Decision, EventKind, HookEvent, ToolCall, ToolKind

TOOL_KINDS = {
    "Bash": ToolKind.SHELL,
    "exec_command": ToolKind.SHELL,
    "apply_patch": ToolKind.EDIT,
    "Agent": ToolKind.SUBAGENT,
    "spawn_agent": ToolKind.SUBAGENT,
}
SUBAGENT_EVENTS = frozenset({EventKind.SUBAGENT_START, EventKind.SUBAGENT_STOP})
BRIEF_FIELDS = ("prompt", "message")
SUPPORTED = {
    EventKind.PRE_TOOL: frozenset({Action.BLOCK, Action.INJECT, Action.REWRITE}),
    EventKind.POST_TOOL: frozenset({Action.BLOCK, Action.INJECT, Action.REPLACE_OUTPUT}),
    EventKind.STOP: frozenset({Action.BLOCK}),
    EventKind.SUBAGENT_STOP: frozenset({Action.BLOCK}),
    EventKind.SESSION_START: frozenset({Action.INJECT}),
    EventKind.PRE_COMPACT: frozenset({Action.BLOCK}),
    EventKind.PROMPT: frozenset({Action.BLOCK, Action.INJECT}),
    EventKind.SUBAGENT_START: frozenset(),
    EventKind.MODEL_REQUEST: frozenset(),
}


def parse_call(payload: dict) -> ToolCall:
    """Read the tool name, input and (after the call) response.

    `apply_patch` carries the patch in `command`; its file headers give the paths. A shell call
    that runs `apply_patch` with an inline patch is an edit too. The input of
    `spawn_agent` is not documented, so the brief is the first of `prompt` or `message` and the
    agent type is `agent_type` (best effort).
    """
    name = text(payload, "tool_name")
    kind = TOOL_KINDS.get(name, ToolKind.OTHER)
    tool_input = mapping(payload, "tool_input")
    command = text(tool_input, "command")
    if kind is ToolKind.SHELL and is_patch_command(command):
        kind = ToolKind.EDIT
    is_patch = kind is ToolKind.EDIT
    return ToolCall(
        kind=kind,
        name=name,
        command="" if is_patch else command,
        paths=patch_paths(command) if is_patch else (),
        deleted=patch_deletes(command) if is_patch else (),
        prompt=next((text(tool_input, key) for key in BRIEF_FIELDS if text(tool_input, key)), ""),
        subagent=text(tool_input, "agent_type"),
        output=response_text(payload.get("tool_response")),
    )


def acting_agent(payload: dict, kind: EventKind) -> str | None:
    """Subagent type on subagent start and stop, unknown on tool events, else the main agent."""
    if kind in SUBAGENT_EVENTS:
        return text(payload, "agent_type")
    return None if kind in TOOL_EVENTS else MAIN_AGENT


def parse(payload: dict) -> HookEvent | None:
    """Neutral event, or None for an event the kit does not handle."""
    return parse_event(payload, parse_call, acting_agent)


def output_body(event: HookEvent, decision: Decision, payload: dict) -> dict:
    """Output JSON for a decision the event supports. Replaced output goes through block."""
    kind = event.kind
    match decision.action:
        case Action.BLOCK if kind is EventKind.PRE_TOOL:
            return deny(decision.text)
        case Action.BLOCK if kind is EventKind.PRE_COMPACT:
            return {"continue": False, "stopReason": decision.text}
        case Action.BLOCK | Action.REPLACE_OUTPUT:
            return top_block(decision.text)
        case Action.REWRITE:
            return rewrite_input(payload, decision.command)
        case _:
            return inject(kind, decision.text)


def render(event: HookEvent, decision: Decision, payload: dict) -> HookOutput:
    """Hook stdout for the decision."""
    return render_json(event, decision, payload, output_body)


ADAPTER = Adapter(parse=parse, render=render, supported=SUPPORTED)
