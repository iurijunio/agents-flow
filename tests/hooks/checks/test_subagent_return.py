from agents_flow.hooks.checks.quality_subagent import record_changed
from agents_flow.hooks.checks.subagent_return import check_subagent_return
from agents_flow.hooks.events import Action, EventKind
from tests.hooks.hook_context import make_context, make_event
from tests.hooks.quality.project_repo import function_text, init_project

ENVELOPE = "STATUS: done\nRESULT: ok\nEVIDENCE: a.py:1\nDECISION_NEEDED: none"


def test_envelope_and_quality_reasons_are_joined(tmp_path):
    project = init_project(tmp_path)
    project.write("new.py", function_text("long", 45))
    event = make_event(EventKind.SUBAGENT_STOP, tmp_path, agent="implementer", text="no envelope")
    decision = check_subagent_return(event, make_context(tmp_path))
    assert decision.action is Action.BLOCK
    assert "function-lines" in decision.text
    assert "Return rejected" in decision.text


def test_envelope_block_keeps_the_start_record(tmp_path):
    project = init_project(tmp_path)
    project.write("main_agent.py", function_text("long", 45))
    context = make_context(tmp_path)
    fields = {"agent": "implementer", "agent_id": "a1"}
    record_changed(make_event(EventKind.SUBAGENT_START, tmp_path, **fields), context)
    first = make_event(EventKind.SUBAGENT_STOP, tmp_path, text="no envelope", **fields)
    assert check_subagent_return(first, context).action is Action.BLOCK
    second = make_event(EventKind.SUBAGENT_STOP, tmp_path, text=ENVELOPE, **fields)
    assert check_subagent_return(second, context).action is Action.ALLOW
