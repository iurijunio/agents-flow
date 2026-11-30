"""Turn end: a shell-written file that breaks a rule blocks twice, then the turn ends."""

from dataclasses import replace

from agents_flow.config.model import Config, QualityConfig
from agents_flow.hooks.checks.quality_turn_end import check_quality_turn_end
from agents_flow.hooks.events import Action, EventKind
from tests.hooks.hook_context import make_context, make_event
from tests.hooks.quality.project_repo import function_text, init_project


def test_shell_write_blocks_twice_then_passes(tmp_path):
    project = init_project(tmp_path)
    project.write("app.py", function_text("long", 45))
    context = make_context(tmp_path)
    event = make_event(EventKind.STOP, tmp_path)
    first, second, third = (check_quality_turn_end(event, context) for _ in range(3))
    assert [first.action, second.action, third.action] == [Action.BLOCK, Action.BLOCK, Action.ALLOW]
    assert "app.py:1 function-lines (45 > 40) long" in second.text
    assert "list them for the user" in second.text
    assert check_quality_turn_end(event, context).action is Action.BLOCK


def test_clean_project_passes_and_resets(tmp_path):
    project = init_project(tmp_path)
    project.write("app.py", function_text("long", 45))
    context = make_context(tmp_path)
    event = make_event(EventKind.STOP, tmp_path)
    check_quality_turn_end(event, context)
    project.write("app.py", function_text("short", 5))
    assert check_quality_turn_end(event, context).action is Action.ALLOW
    project.write("app.py", function_text("long", 45))
    again = check_quality_turn_end(event, context)
    assert again.action is Action.BLOCK
    assert "(1 of 2)" in again.text


def test_gate_off_allows(tmp_path):
    project = init_project(tmp_path)
    project.write("app.py", function_text("long", 45))
    config = replace(Config(), quality=QualityConfig(enabled=False))
    event = make_event(EventKind.STOP, tmp_path)
    assert check_quality_turn_end(event, make_context(tmp_path, config)).action is Action.ALLOW
