import json
from pathlib import Path

import pytest

from agents_flow.hooks.adapters.claude import parse, render
from agents_flow.hooks.adapters.contract import PayloadError
from agents_flow.hooks.events import MAIN_AGENT, Decision, EventKind, ToolKind


def output(event, decision, payload) -> dict:
    return json.loads(render(event, decision, payload).stdout)


def test_pre_tool_bash_becomes_shell_call(payload):
    event = parse(payload("claude", "pre_tool_bash"))
    assert event.kind is EventKind.PRE_TOOL
    assert (event.session_id, event.cwd, event.agent) == ("abc123", Path("/home/user/my-project"), MAIN_AGENT)
    assert event.call.kind is ToolKind.SHELL
    assert event.call.command == "npm test"
    assert event.call.failed is None


def test_post_tool_write_becomes_edit_with_path(payload):
    event = parse(payload("claude", "post_tool_write"))
    assert event.kind is EventKind.POST_TOOL
    assert event.call.kind is ToolKind.EDIT
    assert event.call.paths == ("/path/to/file.txt",)
    assert event.call.failed is False


def test_subagent_stop_names_the_agent_and_its_return(payload):
    event = parse(payload("claude", "subagent_stop"))
    assert (event.kind, event.agent, event.text) == (EventKind.SUBAGENT_STOP, "Explore", "STATUS: done")
    assert event.transcript == Path("~/.claude/projects/.../abc123.jsonl")


@pytest.mark.parametrize(
    ("name", "kind", "field", "value"),
    [
        ("stop", EventKind.STOP, "repeated", True),
        ("session_start", EventKind.SESSION_START, "detail", "resume"),
        ("pre_compact", EventKind.PRE_COMPACT, "detail", "manual"),
        ("user_prompt", EventKind.PROMPT, "text", "Write a function to calculate the factorial of a number"),
    ],
)
def test_other_events_keep_their_detail(payload, name, kind, field, value):
    event = parse(payload("claude", name))
    assert event.kind is kind
    assert getattr(event, field) == value


def test_read_with_range_and_agent_call():
    base = {"session_id": "s", "cwd": "/p", "hook_event_name": "PreToolUse", "agent_type": "scout"}
    read = parse(base | {"tool_name": "Read", "tool_input": {"file_path": "/p/a.py", "limit": 20}})
    agent = parse(
        base | {"tool_name": "Agent", "tool_input": {"prompt": "Goal: x", "subagent_type": "scout"}}
    )
    assert (read.call.kind, read.call.ranged, read.agent) == (ToolKind.READ, True, "scout")
    assert (agent.call.kind, agent.call.prompt, agent.call.subagent) == (
        ToolKind.SUBAGENT,
        "Goal: x",
        "scout",
    )


def test_unknown_event_is_none_and_bad_payload_raises():
    assert parse({"hook_event_name": "Notification", "session_id": "s", "cwd": "/p"}) is None
    with pytest.raises(PayloadError, match="session_id"):
        parse({"hook_event_name": "Stop", "cwd": "/p"})
    with pytest.raises(PayloadError, match="JSON object"):
        parse(["not", "an", "object"])


def test_pre_tool_block_ask_and_rewrite(payload):
    data = payload("claude", "pre_tool_bash")
    event = parse(data)
    deny = output(event, Decision.block("DECISION_NEEDED: push"), data)["hookSpecificOutput"]
    ask = output(event, Decision.ask("confirm push"), data)["hookSpecificOutput"]
    rewrite = output(event, Decision.rewrite("npm test 2>&1 | tail"), data)["hookSpecificOutput"]
    assert deny == {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": "DECISION_NEEDED: push",
    }
    assert (ask["permissionDecision"], ask["permissionDecisionReason"]) == ("ask", "confirm push")
    assert rewrite["permissionDecision"] == "allow"
    assert rewrite["updatedInput"] == data["tool_input"] | {"command": "npm test 2>&1 | tail"}


def test_stop_block_and_inject(payload):
    data = payload("claude", "stop")
    event = parse(data)
    assert output(event, Decision.block("add the envelope"), data) == {
        "decision": "block",
        "reason": "add the envelope",
    }
    assert output(event, Decision.inject("note"), data) == {
        "hookSpecificOutput": {"hookEventName": "Stop", "additionalContext": "note"}
    }


def test_replace_output_keeps_the_shell_response_shape():
    data = {
        "session_id": "s",
        "cwd": "/p",
        "hook_event_name": "PostToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": "pytest"},
        "tool_response": {"stdout": "long", "stderr": "err", "interrupted": False, "isImage": False},
    }
    body = output(parse(data), Decision.replace_output("3 failed"), data)["hookSpecificOutput"]
    assert body["updatedToolOutput"] == {
        "stdout": "3 failed",
        "stderr": "",
        "interrupted": False,
        "isImage": False,
    }


def test_allow_is_silent_and_pre_compact_injects_plain_text(payload):
    data = payload("claude", "pre_compact")
    event = parse(data)
    assert render(event, Decision.allow(), data).stdout == ""
    assert render(event, Decision.inject("keep the ledger"), data).stdout == "keep the ledger"


def test_skill_call_names_the_skill():
    base = {"session_id": "s", "cwd": "/p", "hook_event_name": "PreToolUse"}
    call = parse(base | {"tool_name": "Skill", "tool_input": {"skill": "autonomous"}}).call
    assert (call.kind, call.skill) == (ToolKind.SKILL, "autonomous")
