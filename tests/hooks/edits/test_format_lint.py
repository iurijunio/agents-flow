import sys

from agents_flow.config.model import Config
from agents_flow.hooks.edits import HANDLERS
from agents_flow.hooks.edits.format_lint import check_edit, problem_lines
from agents_flow.hooks.events import Action, EventKind, ToolCall, ToolKind
from tests.hooks.hook_context import make_context, post_tool

PYTHON = sys.executable.replace("\\", "/")
LINT = "import sys; print(sys.argv[1] + ':1: E1 bad'); print('Found 1 error'); sys.exit(1)"
CLEAN = "import sys; sys.exit(0)"


def edited(root, *paths, deleted=()):
    return post_tool(root, ToolCall(ToolKind.EDIT, "Edit", paths=paths, deleted=deleted))


def config(script):
    return Config(lint_commands={"py": f'{PYTHON} -c "{script}" {{path}}'})


def test_lint_problems_and_their_count(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n", encoding="utf-8")
    decision = check_edit(edited(tmp_path, "a.py"), make_context(tmp_path, config(LINT)))
    assert decision.action is Action.INJECT
    lines = decision.text.splitlines()
    assert lines[0] == "Lint: 1 problem line(s) in a.py:"
    assert lines[1].endswith("a.py:1: E1 bad")
    assert lines[2:] == []


def test_clean_file_is_quiet(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n", encoding="utf-8")
    assert check_edit(edited(tmp_path, "a.py"), make_context(tmp_path, config(CLEAN))).action is Action.ALLOW


def test_other_types_deleted_and_missing_files_are_skipped(tmp_path):
    (tmp_path / "a.md").write_text("x", encoding="utf-8")
    (tmp_path / "b.py").write_text("x", encoding="utf-8")
    event = edited(tmp_path, "a.md", "b.py", "gone.py", deleted=("b.py",))
    assert check_edit(event, make_context(tmp_path, config(LINT))).action is Action.ALLOW


def test_missing_command_is_skipped(tmp_path):
    (tmp_path / "a.py").write_text("x", encoding="utf-8")
    context = make_context(tmp_path, Config(format_commands={"py": "no-such-formatter-xyz {path}"}))
    assert check_edit(edited(tmp_path, "a.py"), context).action is Action.ALLOW


def test_problem_lines_fall_back_to_all_lines(tmp_path):
    assert problem_lines("\nbad thing\n", tmp_path / "a.py") == ["bad thing"]


def test_handler_is_on_post_tool():
    assert HANDLERS[EventKind.POST_TOOL] == (check_edit,)
