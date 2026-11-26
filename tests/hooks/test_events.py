import dataclasses

import pytest

from agents_flow.hooks.events import Action, Decision, HookEvent, ToolCall, ToolKind


@pytest.mark.parametrize(
    ("decision", "action", "text", "command"),
    [
        (Decision.allow(), Action.ALLOW, "", ""),
        (Decision.block("why"), Action.BLOCK, "why", ""),
        (Decision.ask("sure?"), Action.ASK, "sure?", ""),
        (Decision.inject("ctx"), Action.INJECT, "ctx", ""),
        (Decision.rewrite("ls"), Action.REWRITE, "", "ls"),
        (Decision.replace_output("short"), Action.REPLACE_OUTPUT, "short", ""),
        (Decision.append_prompt("hand off"), Action.APPEND_PROMPT, "hand off", ""),
    ],
)
def test_decision_constructors(decision, action, text, command):
    assert (decision.action, decision.text, decision.command) == (action, text, command)


def test_event_and_call_are_frozen(tmp_path):
    event = HookEvent(kind="stop", session_id="s", cwd=tmp_path, call=ToolCall(ToolKind.SHELL, "Bash"))
    with pytest.raises(dataclasses.FrozenInstanceError):
        event.agent = "x"
    with pytest.raises(dataclasses.FrozenInstanceError):
        event.call.command = "x"
