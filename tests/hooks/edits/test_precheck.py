from dataclasses import replace

from agents_flow.config.model import Config, QualityConfig
from agents_flow.hooks.edits import HANDLERS
from agents_flow.hooks.edits.precheck import check_write
from agents_flow.hooks.events import Action, EventKind, ToolCall, ToolKind
from tests.hooks.hook_context import make_context, make_event
from tests.hooks.quality.project_repo import function_text, init_project

LONG = function_text("long", 45)
SHORT = function_text("short", 5)


def call(**fields):
    return ToolCall(ToolKind.EDIT, "write", **fields)


def before(root, tool_call):
    return make_event(EventKind.PRE_TOOL, root, call=tool_call)


def test_write_of_a_long_function_blocks(tmp_path):
    decision = check_write(before(tmp_path, call(paths=("a.py",), content=LONG)), make_context(tmp_path))
    assert decision.action is Action.BLOCK
    assert "a.py:1 function-lines (45 > 40) long" in decision.text


def test_clean_write_is_quiet(tmp_path):
    decision = check_write(before(tmp_path, call(paths=("a.py",), content=SHORT)), make_context(tmp_path))
    assert decision.action is Action.ALLOW


def test_non_code_and_unknown_text_are_skipped(tmp_path):
    context = make_context(tmp_path)
    notes = call(paths=("a.md",), content=LONG)
    patch = call(paths=("a.py",), content="")
    assert check_write(before(tmp_path, notes), context).action is Action.ALLOW
    assert check_write(before(tmp_path, patch), context).action is Action.ALLOW


def test_edit_replaces_the_current_text(tmp_path):
    (tmp_path / "a.py").write_text(SHORT, encoding="utf-8")
    tool_call = call(paths=("a.py",), old_text=SHORT, new_text=LONG)
    decision = check_write(before(tmp_path, tool_call), make_context(tmp_path))
    assert decision.action is Action.BLOCK


def test_edit_with_an_ambiguous_match_is_skipped(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\nx = 1\n", encoding="utf-8")
    tool_call = call(paths=("a.py",), old_text="x = 1\n", new_text=LONG)
    assert check_write(before(tmp_path, tool_call), make_context(tmp_path)).action is Action.ALLOW


def test_before_write_off_allows_the_call(tmp_path):
    config = replace(Config(), quality=QualityConfig(before_write=False))
    event = before(tmp_path, call(paths=("a.py",), content=LONG))
    assert check_write(event, make_context(tmp_path, config)).action is Action.ALLOW


def test_legacy_file_may_keep_its_own_findings(tmp_path):
    project = init_project(tmp_path)
    project.write("a.py", LONG)
    project.set_baseline(project.commit())
    decision = check_write(before(tmp_path, call(paths=("a.py",), content=LONG)), make_context(tmp_path))
    assert decision.action is Action.ALLOW


def test_legacy_file_may_not_get_worse(tmp_path):
    project = init_project(tmp_path)
    project.write("a.py", SHORT)
    project.set_baseline(project.commit())
    decision = check_write(before(tmp_path, call(paths=("a.py",), content=LONG)), make_context(tmp_path))
    assert decision.action is Action.BLOCK


def test_handler_is_on_pre_tool():
    assert HANDLERS[EventKind.PRE_TOOL] == (check_write,)
