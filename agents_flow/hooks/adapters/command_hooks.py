"""Shared shape of Claude Code and Codex command hooks: event names, common fields, output JSON."""

import json
from collections.abc import Callable
from pathlib import Path

from agents_flow.hooks.adapters.contract import (
    HookOutput,
    mapping,
    optional_path,
    require_object,
    require_text,
    text,
    token_count,
)
from agents_flow.hooks.events import Action, Decision, EventKind, HookEvent, ToolCall

EVENT_KINDS = {
    "PreToolUse": EventKind.PRE_TOOL,
    "PostToolUse": EventKind.POST_TOOL,
    "Stop": EventKind.STOP,
    "SubagentStop": EventKind.SUBAGENT_STOP,
    "SessionStart": EventKind.SESSION_START,
    "PreCompact": EventKind.PRE_COMPACT,
    "UserPromptSubmit": EventKind.PROMPT,
    "SubagentStart": EventKind.SUBAGENT_START,
    "PostModelRequest": EventKind.MODEL_REQUEST,
}
EVENT_NAMES = {kind: name for name, kind in EVENT_KINDS.items()}
TOOL_EVENTS = frozenset({EventKind.PRE_TOOL, EventKind.POST_TOOL})
TEXT_FIELDS = {
    EventKind.PROMPT: "prompt",
    EventKind.STOP: "last_assistant_message",
    EventKind.SUBAGENT_STOP: "last_assistant_message",
}
CallParser = Callable[[dict], ToolCall]
AgentReader = Callable[[dict, EventKind], str | None]
BodyBuilder = Callable[[HookEvent, Decision, dict], dict]


def parse_event(payload: object, parse_call: CallParser, agent_of: AgentReader) -> HookEvent | None:
    """Neutral event, or None for an event the kit does not handle."""
    payload = require_object(payload)
    kind = EVENT_KINDS.get(text(payload, "hook_event_name"))
    if kind is None:
        return None
    field = TEXT_FIELDS.get(kind)
    return HookEvent(
        kind=kind,
        session_id=require_text(payload, "session_id"),
        cwd=Path(require_text(payload, "cwd")),
        agent=agent_of(payload, kind),
        call=parse_call(payload) if kind in TOOL_EVENTS else None,
        text=text(payload, field) if field else "",
        repeated=payload.get("stop_hook_active") is True,
        detail=text(payload, "source") or text(payload, "trigger"),
        transcript=optional_path(payload, "transcript_path"),
        agent_id=text(payload, "agent_id"),
        tokens=token_count(payload.get("token_usage")),
    )


def specific(kind: EventKind, **fields: object) -> dict:
    """A `hookSpecificOutput` object for the event."""
    return {"hookSpecificOutput": {"hookEventName": EVENT_NAMES[kind], **fields}}


def top_block(reason: str) -> dict:
    """The top-level `decision: "block"` output."""
    return {"decision": "block", "reason": reason}


def deny(reason: str) -> dict:
    """PreToolUse output that denies the call."""
    return specific(EventKind.PRE_TOOL, permissionDecision="deny", permissionDecisionReason=reason)


def rewrite_input(payload: dict, command: str) -> dict:
    """PreToolUse output that runs the call with a new command. It also skips the permission prompt."""
    updated = {**mapping(payload, "tool_input"), "command": command}
    return specific(EventKind.PRE_TOOL, permissionDecision="allow", updatedInput=updated)


def inject(kind: EventKind, context: str) -> dict:
    """Output that adds context for the model."""
    return specific(kind, additionalContext=context)


def render_json(event: HookEvent, decision: Decision, payload: dict, body: BodyBuilder) -> HookOutput:
    """Empty stdout for allow, else the output JSON the tool's builder makes."""
    if decision.action is Action.ALLOW:
        return HookOutput()
    return HookOutput(json.dumps(body(event, decision, payload)))
