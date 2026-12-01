"""OpenCode: the JSON contract between the kit's plugin shim and the runner.

OpenCode has no command hooks. The kit's V2 plugin shim (written by the installer stage) calls
the runner with one JSON object on stdin and reads one JSON object from stdout.

Input (format 1):
    {"format": 1, "hook": <HOOK>, "sessionID": str, "directory": str, "agent": str | null,
     "agentMode": "primary" | "subagent" | null, "tool": str, "input": {...},
     "status": "completed" | "error", "exit": int | null, "output": str, "text": str}
    HOOK is one of: "tool.before" (`ctx.tool.hook("execute.before")`), "tool.after"
    (`"execute.after"`), "start" (first `ctx.session.hook("context")` of a session), "prompt"
    (`ctx.session.hook("prompt")`), "compaction" (`ctx.session.hook("compaction")`), "idle"
    (`session.idle` from `ctx.event.subscribe()`). `tool`, `input`, `status`, `exit` and `output`
    are sent on tool hooks (`exit` is the shell exit code from `result.metadata.exit`: OpenCode
    reports a failed command as "completed"); `text` is the prompt text on "prompt". The shim
    fills `agent` from the session's `context` hook or `permission.evaluate`, and `agentMode`
    from the agent's mode. A primary agent (`agentMode` "primary", or the built-in "build" and
    "plan") is the main agent.
Output: empty stdout means allow. Otherwise
    {"format": 1, "action": "block" | "inject" | "rewrite" | "replace_output" | "append_prompt",
     "text": str, "command": str}
    The shim throws `text` on "tool.before" block, sets `input.command` on rewrite, replaces the
    tool result with `text` on "tool.after" (replace_output, and block on a subagent call), and
    appends `text` to the system or prompt on inject (to the tool result on "tool.after"), and
    appends `text` to `event.prompt.text` on append_prompt. On "idle" a block sends `text` to the
    session as a new prompt, so a "reject once" Stop check is real: the next idle passes.
A "tool.after" on the subagent tool becomes SUBAGENT_STOP, because OpenCode has no such event.
Source: https://opencode.ai/docs/build/plugins/server/ (see "Hook capabilities" in docs/design.md).
"""

import json
from dataclasses import dataclass
from pathlib import Path

from agents_flow.hooks.adapters.contract import (
    Adapter,
    HookOutput,
    PayloadError,
    mapping,
    require_object,
    require_text,
    text,
)
from agents_flow.hooks.adapters.patch_text import patch_deletes, patch_paths
from agents_flow.hooks.events import MAIN_AGENT, Action, Decision, EventKind, HookEvent, ToolCall, ToolKind

SHIM_FORMAT = 1
HOOK_KINDS = {
    "tool.before": EventKind.PRE_TOOL,
    "tool.after": EventKind.POST_TOOL,
    "start": EventKind.SESSION_START,
    "prompt": EventKind.PROMPT,
    "compaction": EventKind.PRE_COMPACT,
    "idle": EventKind.STOP,
}
TOOL_HOOKS = frozenset({"tool.before", "tool.after"})
TOOL_KINDS = {
    "shell": ToolKind.SHELL,
    "bash": ToolKind.SHELL,
    "read": ToolKind.READ,
    "edit": ToolKind.EDIT,
    "write": ToolKind.EDIT,
    "patch": ToolKind.EDIT,
    "grep": ToolKind.SEARCH,
    "glob": ToolKind.SEARCH,
    "subagent": ToolKind.SUBAGENT,
    "task": ToolKind.SUBAGENT,
    "skill": ToolKind.SKILL,
}
RANGE_FIELDS = ("offset", "limit")
PRIMARY_MODE = "primary"
BUILT_IN_PRIMARY_AGENTS = frozenset({"build", "plan"})
SUPPORTED = {
    EventKind.PRE_TOOL: frozenset({Action.BLOCK, Action.REWRITE}),
    EventKind.POST_TOOL: frozenset({Action.INJECT, Action.REPLACE_OUTPUT}),
    EventKind.SUBAGENT_STOP: frozenset({Action.BLOCK, Action.REPLACE_OUTPUT}),
    EventKind.SESSION_START: frozenset({Action.INJECT}),
    EventKind.PRE_COMPACT: frozenset({Action.INJECT}),
    EventKind.PROMPT: frozenset({Action.INJECT, Action.APPEND_PROMPT}),
    EventKind.STOP: frozenset({Action.BLOCK}),
}


def parse_call(payload: dict) -> ToolCall:
    """Read the tool id, its input and (after the call) its status and output.

    The `patch` tool carries an `apply_patch` style patch in `patchText`; its headers give paths.
    """
    name = text(payload, "tool")
    tool_input = mapping(payload, "input")
    status = text(payload, "status")
    patch = text(tool_input, "patchText")
    direct = (text(tool_input, "filePath"), text(tool_input, "path"))
    return ToolCall(
        kind=TOOL_KINDS.get(name, ToolKind.OTHER),
        name=name,
        command=text(tool_input, "command"),
        paths=tuple(value for value in direct if value) + patch_paths(patch),
        deleted=patch_deletes(patch),
        ranged=any(key in tool_input for key in RANGE_FIELDS),
        prompt=text(tool_input, "prompt"),
        subagent=text(tool_input, "subagent_type") or text(tool_input, "agent"),
        skill=text(tool_input, "id") or text(tool_input, "name"),
        output=text(payload, "output"),
        failed=call_failed(status, payload.get("exit")),
        content=text(tool_input, "content"),
        old_text=text(tool_input, "oldString"),
        new_text=text(tool_input, "newString"),
    )


def call_failed(status: str, exit_code: object) -> bool | None:
    """An "error" status or a non-zero shell exit code; None before the call ran."""
    if not status:
        return None
    nonzero = isinstance(exit_code, int) and not isinstance(exit_code, bool) and exit_code != 0
    return status == "error" or nonzero


def event_kind(hook: str, call: ToolCall | None) -> EventKind:
    """Neutral kind of a shim hook. A finished subagent call is a subagent stop."""
    kind = HOOK_KINDS[hook]
    if kind is EventKind.POST_TOOL and call is not None and call.kind is ToolKind.SUBAGENT:
        return EventKind.SUBAGENT_STOP
    return kind


def parse(payload: dict) -> HookEvent | None:
    """Neutral event, or None for a hook the kit does not handle."""
    payload = require_object(payload)
    if payload.get("format") != SHIM_FORMAT:
        raise PayloadError(f"shim payload format must be {SHIM_FORMAT}")
    hook = text(payload, "hook")
    if hook not in HOOK_KINDS:
        return None
    call = parse_call(payload) if hook in TOOL_HOOKS else None
    kind = event_kind(hook, call)
    if kind is EventKind.SUBAGENT_STOP and call is not None:
        return subagent_stop(payload, call)
    return HookEvent(
        kind=kind,
        session_id=require_text(payload, "sessionID"),
        cwd=Path(require_text(payload, "directory")),
        agent=acting_agent(payload),
        call=call,
        text=text(payload, "text"),
    )


def acting_agent(payload: dict) -> str | None:
    """MAIN_AGENT for a primary agent, the subagent name, or None when the shim does not know."""
    agent = payload.get("agent")
    if not isinstance(agent, str) or not agent:
        return None
    if text(payload, "agentMode") == PRIMARY_MODE or agent in BUILT_IN_PRIMARY_AGENTS:
        return MAIN_AGENT
    return agent


def subagent_stop(payload: dict, call: ToolCall) -> HookEvent:
    """A finished subagent call: the acting agent is the subagent, its return is the text."""
    return HookEvent(
        kind=EventKind.SUBAGENT_STOP,
        session_id=require_text(payload, "sessionID"),
        cwd=Path(require_text(payload, "directory")),
        agent=call.subagent or None,
        call=call,
        text=call.output,
    )


@dataclass(frozen=True)
class ShimReply:
    """What the runner sends back to the shim (format SHIM_FORMAT)."""

    action: Action
    text: str = ""
    command: str = ""

    def to_json(self) -> str:
        body = {"format": SHIM_FORMAT, "action": str(self.action), "text": self.text, "command": self.command}
        return json.dumps(body)


def render(event: HookEvent, decision: Decision, payload: dict) -> HookOutput:
    """Shim stdout for the decision; empty for allow."""
    if decision.action is Action.ALLOW:
        return HookOutput()
    return HookOutput(ShimReply(decision.action, decision.text, decision.command).to_json())


ADAPTER = Adapter(parse=parse, render=render, supported=SUPPORTED)
