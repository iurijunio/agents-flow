import pytest

from agents_flow.hooks.events import Action, Decision, EventKind, HookEvent, ToolKind
from agents_flow.hooks.fallback import degrade


@pytest.mark.parametrize(
    ("decision", "supported", "expected"),
    [
        (Decision.ask("r"), {Action.ASK, Action.BLOCK}, Action.ASK),
        (Decision.append_prompt("r"), {Action.APPEND_PROMPT}, Action.APPEND_PROMPT),
        (Decision.append_prompt("r"), {Action.BLOCK}, Action.BLOCK),
        (Decision.ask("r"), {Action.BLOCK}, Action.BLOCK),
        (Decision.ask("r"), {Action.INJECT}, Action.INJECT),
        (Decision.block("r"), set(), Action.ALLOW),
        (Decision.replace_output("r"), {Action.INJECT}, Action.INJECT),
        (Decision.rewrite("ls"), set(), Action.ALLOW),
    ],
)
def test_degrade_walks_to_a_supported_action(shell_event, decision, supported, expected):
    result = degrade(shell_event(), decision, frozenset(supported))
    assert result.action is expected
    assert result.text == decision.text


def test_rewrite_needs_a_shell_call(shell_event):
    event = shell_event(tool=ToolKind.READ)
    assert degrade(event, Decision.rewrite("ls"), frozenset({Action.REWRITE})).action is Action.ALLOW


def test_rewrite_without_a_call_is_allowed(tmp_path):
    stop = HookEvent(kind=EventKind.STOP, session_id="s", cwd=tmp_path)
    assert degrade(stop, Decision.rewrite("ls"), frozenset({Action.REWRITE})).action is Action.ALLOW
