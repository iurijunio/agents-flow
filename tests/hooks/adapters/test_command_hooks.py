import pytest

from agents_flow.hooks.adapters.command_hooks import EVENT_KINDS, deny, parse_event, rewrite_input
from agents_flow.hooks.adapters.contract import PayloadError
from agents_flow.hooks.events import EventKind, ToolCall, ToolKind


def call_of(payload):
    return ToolCall(ToolKind.OTHER, payload.get("tool_name", ""))


def no_agent(payload, kind):
    return None


def test_every_kit_event_has_a_name():
    assert set(EVENT_KINDS.values()) == set(EventKind)


def test_parse_event_reads_common_fields_and_skips_calls_on_other_events():
    stop = parse_event(
        {"session_id": "s", "cwd": "/p", "hook_event_name": "Stop", "last_assistant_message": "hi"},
        call_of,
        no_agent,
    )
    assert (stop.kind, stop.text, stop.call, stop.agent) == (EventKind.STOP, "hi", None, None)
    tool = parse_event({"session_id": "s", "cwd": "/p", "hook_event_name": "PreToolUse"}, call_of, no_agent)
    assert tool.call == ToolCall(ToolKind.OTHER, "")


def test_parse_event_needs_cwd():
    with pytest.raises(PayloadError, match="cwd"):
        parse_event({"session_id": "s", "hook_event_name": "Stop"}, call_of, no_agent)


def test_deny_and_rewrite_shapes():
    assert deny("no")["hookSpecificOutput"]["permissionDecision"] == "deny"
    body = rewrite_input({"tool_input": {"command": "a", "timeout": 5}}, "b")["hookSpecificOutput"]
    assert body["updatedInput"] == {"command": "b", "timeout": 5}
