import pytest

from agents_flow.hooks.events import MAIN_AGENT, Action, EventKind, ToolCall, ToolKind
from agents_flow.hooks.guards.test_guard import TEXT, guard_tests
from agents_flow.hooks.tracking.subagents import record_start
from tests.hooks.hook_context import make_context, make_event


def run(root, command, agent):
    call = ToolCall(ToolKind.SHELL, "Bash", command=command)
    return make_event(EventKind.PRE_TOOL, root, call=call, agent=agent)


@pytest.mark.parametrize("agent", [MAIN_AGENT, "implementer"])
def test_tests_outside_the_verifier_are_blocked(tmp_path, agent):
    decision = guard_tests(run(tmp_path, "python -m pytest -q", agent), make_context(tmp_path))
    assert (decision.action, decision.text) == (Action.BLOCK, TEXT)


def test_verifier_runs_tests(tmp_path):
    assert guard_tests(run(tmp_path, "npm test", "verifier"), make_context(tmp_path)).action is Action.ALLOW


def test_other_commands_pass(tmp_path):
    assert guard_tests(run(tmp_path, "git status", MAIN_AGENT), make_context(tmp_path)).action is Action.ALLOW


@pytest.mark.parametrize(
    ("runs", "action"),
    [
        (("verifier",), Action.ALLOW),
        (("verifier", "implementer"), Action.BLOCK),
        ((), Action.BLOCK),
    ],
)
def test_unknown_agent_uses_the_active_subagents(tmp_path, runs, action):
    context = make_context(tmp_path)
    for number, agent in enumerate(runs):
        record_start(
            make_event(EventKind.SUBAGENT_START, tmp_path, agent=agent, agent_id=str(number)), context
        )
    assert guard_tests(run(tmp_path, "go test ./...", None), context).action is action
