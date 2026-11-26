from agents_flow.hooks.events import Action, EventKind, ToolCall, ToolKind
from agents_flow.hooks.guards import HANDLERS
from agents_flow.hooks.guards.brief_guard import guard_brief, missing_fields
from agents_flow.hooks.guards.decision_gate import gate_decisions
from agents_flow.hooks.guards.read_guard import guard_reads
from agents_flow.hooks.guards.test_guard import guard_tests
from tests.hooks.hook_context import make_context, make_event

FULL = "Goal: find X.\nScope: src/\n**Done when:** X is found.\n- Return: the path."


def spawn(root, prompt):
    call = ToolCall(ToolKind.SUBAGENT, "Agent", prompt=prompt, subagent="scout")
    return make_event(EventKind.PRE_TOOL, root, call=call)


def test_full_brief_passes(tmp_path):
    assert missing_fields(FULL) == []
    assert guard_brief(spawn(tmp_path, FULL), make_context(tmp_path)).action is Action.ALLOW


def test_missing_fields_are_listed(tmp_path):
    decision = guard_brief(spawn(tmp_path, "Goal: find X.\nscope: src/"), make_context(tmp_path))
    assert decision.action is Action.BLOCK
    assert decision.text.startswith("Delegation brief lacks: Done when, Return.")


def test_empty_brief_skips_the_check(tmp_path):
    assert guard_brief(spawn(tmp_path, ""), make_context(tmp_path)).action is Action.ALLOW


def test_field_name_inside_a_sentence_does_not_count():
    assert "Goal" in missing_fields("The Goal: is not a label here.\nScope: a\nDone when: b\nReturn: c")


def test_guards_run_on_pre_tool():
    assert HANDLERS[EventKind.PRE_TOOL] == (gate_decisions, guard_reads, guard_tests, guard_brief)
