import json
from pathlib import Path

import pytest

from agents_flow.hooks.adapters.contract import PayloadError
from agents_flow.hooks.adapters.opencode import SUPPORTED, parse, render
from agents_flow.hooks.events import MAIN_AGENT, Action, Decision, EventKind, ToolKind


def test_tool_before_read(payload):
    event = parse(payload("opencode", "tool_before_read"))
    assert (event.kind, event.session_id, event.cwd, event.agent) == (
        EventKind.PRE_TOOL,
        "ses_1",
        Path("/workspace"),
        MAIN_AGENT,
    )
    assert (event.call.kind, event.call.paths, event.call.ranged) == (
        ToolKind.READ,
        ("/workspace/.env",),
        False,
    )


def test_finished_subagent_call_is_a_subagent_stop(payload):
    event = parse(payload("opencode", "tool_after_subagent"))
    assert (event.kind, event.agent, event.text) == (EventKind.SUBAGENT_STOP, "scout", "STATUS: done")
    assert event.call.failed is False


def test_session_hooks_map_to_neutral_kinds():
    base = {"format": 1, "sessionID": "s", "directory": "/w"}
    assert parse(base | {"hook": "idle"}).kind is EventKind.STOP
    assert parse(base | {"hook": "start"}).kind is EventKind.SESSION_START
    prompt = parse(base | {"hook": "prompt", "text": "hello"})
    assert (prompt.kind, prompt.text, prompt.agent) == (EventKind.PROMPT, "hello", None)
    assert parse(base | {"hook": "unknown"}) is None


def test_wrong_format_raises():
    with pytest.raises(PayloadError, match="format"):
        parse({"format": 2, "hook": "idle", "sessionID": "s", "directory": "/w"})


def test_render_block_and_rewrite(payload):
    data = payload("opencode", "tool_before_read")
    event = parse(data)
    assert render(event, Decision.allow(), data).stdout == ""
    assert json.loads(render(event, Decision.block("no .env"), data).stdout) == {
        "format": 1,
        "action": "block",
        "text": "no .env",
        "command": "",
    }
    assert json.loads(render(event, Decision.rewrite("ls"), data).stdout)["command"] == "ls"


@pytest.mark.parametrize(
    ("agent", "mode", "expected"),
    [
        ("build", None, MAIN_AGENT),
        ("lead", "primary", MAIN_AGENT),
        ("implementer", "subagent", "implementer"),
        (None, None, None),
    ],
)
def test_agent_is_main_for_primary_agents(payload, agent, mode, expected):
    data = {**payload("opencode", "tool_before_read"), "agent": agent, "agentMode": mode}
    assert parse(data).agent == expected


def test_prompt_can_append_text():
    data = {"format": 1, "hook": "prompt", "sessionID": "s", "directory": "/w", "text": "hi"}
    event = parse(data)
    reply = json.loads(render(event, Decision.append_prompt("Hand off."), data).stdout)
    assert (reply["action"], reply["text"]) == (str(Action.APPEND_PROMPT), "Hand off.")


def test_patch_tool_reads_paths_from_patch_text(payload):
    patch = "*** Begin Patch\n*** Update File: a.py\n*** Delete File: b.py\n*** End Patch\n"
    data = {**payload("opencode", "tool_before_read"), "tool": "patch", "input": {"patchText": patch}}
    call = parse(data).call
    assert (call.kind, call.paths, call.deleted) == (ToolKind.EDIT, ("a.py", "b.py"), ("b.py",))


def test_stop_block_is_supported_so_reject_once_is_real():
    assert SUPPORTED[EventKind.STOP] == frozenset({Action.BLOCK})


@pytest.mark.parametrize("field", ["id", "name"])
def test_skill_tool_names_the_skill(payload, field):
    data = {**payload("opencode", "tool_before_read"), "tool": "skill", "input": {field: "autonomous"}}
    call = parse(data).call
    assert (call.kind, call.skill) == (ToolKind.SKILL, "autonomous")


@pytest.mark.parametrize(
    ("status", "exit_code", "expected"),
    [("completed", 3, True), ("completed", 0, False), ("completed", None, False), ("error", None, True)],
)
def test_shell_exit_code_marks_failure(status, exit_code, expected):
    raw = {
        "format": 1,
        "hook": "tool.after",
        "sessionID": "ses_1",
        "directory": "/workspace",
        "tool": "shell",
        "input": {"command": "python -c 'import sys; sys.exit(3)'"},
        "status": status,
        "exit": exit_code,
        "output": "(no output)",
    }
    assert parse(raw).call.failed is expected
