import pytest

from agents_flow.hooks.checks.retry_limit import (
    HANDLERS,
    MAX_FAILURES,
    TEXT,
    call_failed,
    count_failure,
    limit_retries,
)
from agents_flow.hooks.events import Action, EventKind, ToolCall, ToolKind
from tests.hooks.hook_context import make_context, make_event


def call(command, failed=None, output=""):
    return ToolCall(ToolKind.SHELL, "Bash", command=command, failed=failed, output=output)


def ran(root, command, failed=None, output=""):
    return make_event(EventKind.POST_TOOL, root, call=call(command, failed, output))


def runs(root, command):
    return make_event(EventKind.PRE_TOOL, root, call=call(command))


def test_third_run_after_two_failures_is_blocked(tmp_path):
    context = make_context(tmp_path)
    for _ in range(MAX_FAILURES):
        assert limit_retries(runs(tmp_path, "make build"), context).action is Action.ALLOW
        count_failure(ran(tmp_path, "make  build", failed=True), context)
    decision = limit_retries(runs(tmp_path, "make build"), context)
    assert (decision.action, decision.text) == (Action.BLOCK, TEXT)
    assert "STATUS: failed" in TEXT


def test_success_resets_the_count(tmp_path):
    context = make_context(tmp_path)
    count_failure(ran(tmp_path, "make", failed=True), context)
    count_failure(ran(tmp_path, "make", failed=False), context)
    count_failure(ran(tmp_path, "make", failed=True), context)
    assert limit_retries(runs(tmp_path, "make"), context).action is Action.ALLOW


def test_other_commands_keep_their_own_count(tmp_path):
    context = make_context(tmp_path)
    for _ in range(MAX_FAILURES):
        count_failure(ran(tmp_path, "make", failed=True), context)
    assert limit_retries(runs(tmp_path, "make test"), context).action is Action.ALLOW


@pytest.mark.parametrize(
    ("output", "failed"),
    [
        ("Traceback (most recent call last):", True),
        ("npm ERR! fatal: not found", True),
        ("process exited with exit code 2", True),
        ("Found 0 errors.", False),
        ("all good", False),
    ],
)
def test_unknown_result_uses_error_text(output, failed):
    assert call_failed(call("x", None, output)) is failed


def test_tool_answer_wins_over_text():
    assert call_failed(call("x", False, "error")) is False


def test_handlers():
    assert HANDLERS[EventKind.PRE_TOOL] == (limit_retries,)
    assert HANDLERS[EventKind.POST_TOOL] == (count_failure,)
