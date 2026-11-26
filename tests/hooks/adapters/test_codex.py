import json

from agents_flow.hooks.adapters.codex import SUPPORTED, parse, render
from agents_flow.hooks.events import MAIN_AGENT, Action, Decision, EventKind, ToolKind


def output(event, decision, payload) -> dict:
    return json.loads(render(event, decision, payload).stdout)


def test_tool_events_do_not_know_the_agent(payload):
    event = parse(payload("codex", "pre_tool_bash"))
    assert (event.kind, event.agent, event.transcript) == (EventKind.PRE_TOOL, None, None)
    assert (event.call.kind, event.call.command) == (ToolKind.SHELL, "git push")


def test_apply_patch_paths_come_from_file_headers(payload):
    call = parse(payload("codex", "pre_tool_patch")).call
    assert (call.kind, call.command, call.paths) == (ToolKind.EDIT, "", ("src/app.py", "docs/new.md"))


def test_subagent_stop_and_stop_name_the_agent(payload):
    subagent = parse(payload("codex", "subagent_stop"))
    stop = parse({"session_id": "t", "cwd": "/w", "hook_event_name": "Stop", "stop_hook_active": True})
    assert (subagent.agent, subagent.text) == ("scout", "STATUS: done")
    assert (stop.agent, stop.repeated) == (MAIN_AGENT, True)


def test_spawn_agent_brief_is_read_best_effort():
    data = {
        "session_id": "t",
        "cwd": "/w",
        "hook_event_name": "PreToolUse",
        "tool_name": "spawn_agent",
        "tool_input": {"message": "Goal: x", "agent_type": "scout"},
    }
    call = parse(data).call
    assert (call.kind, call.prompt, call.subagent) == (ToolKind.SUBAGENT, "Goal: x", "scout")


def test_session_end_is_not_handled(payload):
    assert parse(payload("codex", "session_end")) is None


def test_ask_is_not_supported():
    assert Action.ASK not in SUPPORTED[EventKind.PRE_TOOL]


def test_pre_tool_deny_and_rewrite(payload):
    data = payload("codex", "pre_tool_bash")
    event = parse(data)
    assert output(event, Decision.block("DECISION_NEEDED: push"), data) == {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": "DECISION_NEEDED: push",
        }
    }
    rewrite = output(event, Decision.rewrite("echo rewritten"), data)["hookSpecificOutput"]
    assert (rewrite["permissionDecision"], rewrite["updatedInput"]) == (
        "allow",
        {"command": "echo rewritten"},
    )


def test_replace_output_uses_block_reason():
    data = {"session_id": "t", "cwd": "/w", "hook_event_name": "PostToolUse", "tool_name": "Bash"}
    event = parse(data)
    assert output(event, Decision.replace_output("2 errors"), data) == {
        "decision": "block",
        "reason": "2 errors",
    }


def test_pre_compact_block_stops_compaction():
    data = {"session_id": "t", "cwd": "/w", "hook_event_name": "PreCompact", "trigger": "auto"}
    assert output(parse(data), Decision.block("busy"), data) == {"continue": False, "stopReason": "busy"}


def test_session_start_inject(payload):
    data = {"session_id": "t", "cwd": "/w", "hook_event_name": "SessionStart", "source": "startup"}
    assert output(parse(data), Decision.inject("Goal: x"), data) == {
        "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "Goal: x"}
    }


def test_patch_lists_deleted_files():
    patch = "*** Begin Patch\n*** Delete File: docs/old.md\n*** Update File: a.py\n*** End Patch\n"
    data = {
        "session_id": "t",
        "cwd": "/w",
        "hook_event_name": "PreToolUse",
        "tool_name": "apply_patch",
        "tool_input": {"command": patch},
    }
    assert parse(data).call.deleted == ("docs/old.md",)


def test_shell_apply_patch_is_an_edit():
    patch = "apply_patch <<'EOF'\n*** Begin Patch\n*** Delete File: migrations/1.py\n*** End Patch\nEOF"
    data = {
        "session_id": "t",
        "cwd": "/w",
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": patch},
    }
    call = parse(data).call
    assert (call.kind, call.command, call.paths, call.deleted) == (
        ToolKind.EDIT,
        "",
        ("migrations/1.py",),
        ("migrations/1.py",),
    )


def test_subagent_start_names_the_run():
    data = {
        "session_id": "t",
        "cwd": "/w",
        "hook_event_name": "SubagentStart",
        "agent_id": "a1",
        "agent_type": "verifier",
    }
    event = parse(data)
    assert (event.kind, event.agent, event.agent_id) == (EventKind.SUBAGENT_START, "verifier", "a1")


def test_model_request_reads_token_usage():
    data = {
        "session_id": "t",
        "cwd": "/w",
        "hook_event_name": "PostModelRequest",
        "token_usage": {"input_tokens": 100, "output_tokens": 20},
    }
    event = parse(data)
    assert (event.kind, event.tokens) == (EventKind.MODEL_REQUEST, 120)
