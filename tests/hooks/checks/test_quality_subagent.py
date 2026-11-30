"""Subagent return: only the files the subagent changed are checked, and a finding blocks it."""

from agents_flow.hooks.checks.quality_subagent import check_subagent_quality, record_changed
from agents_flow.hooks.events import Action, EventKind
from tests.hooks.hook_context import make_context, make_event
from tests.hooks.quality.project_repo import function_text, init_project


def events(root):
    start = make_event(EventKind.SUBAGENT_START, root, agent="implementer", agent_id="a1")
    stop = make_event(EventKind.SUBAGENT_STOP, root, agent="implementer", agent_id="a1")
    return start, stop


def test_changed_file_blocks_the_return(tmp_path):
    project = init_project(tmp_path)
    project.write("before.py", function_text("old_long", 45))
    context = make_context(tmp_path)
    start, stop = events(tmp_path)
    record_changed(start, context)
    project.write("new.py", function_text("new_long", 45))
    decision = check_subagent_quality(stop, context)
    assert decision.action is Action.BLOCK
    assert "new.py:1 function-lines" in decision.text
    assert "before.py" not in decision.text


def test_untouched_files_pass(tmp_path):
    project = init_project(tmp_path)
    project.write("before.py", function_text("old_long", 45))
    context = make_context(tmp_path)
    start, stop = events(tmp_path)
    record_changed(start, context)
    assert check_subagent_quality(stop, context).action is Action.ALLOW


def test_without_start_record_every_changed_file_is_checked(tmp_path):
    project = init_project(tmp_path)
    project.write("before.py", function_text("old_long", 45))
    _, stop = events(tmp_path)
    assert check_subagent_quality(stop, make_context(tmp_path)).action is Action.BLOCK
