import pytest

from agents_flow.hooks.events import Action, EventKind, ToolCall, ToolKind
from agents_flow.hooks.guards.read_guard import SIZE_CAP_BYTES, generated, guard_reads
from tests.hooks.hook_context import make_context, make_event


def read(root, path, ranged=False):
    call = ToolCall(ToolKind.READ, "Read", paths=(path,), ranged=ranged)
    return make_event(EventKind.PRE_TOOL, root, call=call)


def shell(root, command):
    return make_event(EventKind.PRE_TOOL, root, call=ToolCall(ToolKind.SHELL, "Bash", command=command))


@pytest.mark.parametrize(
    "path", ["package-lock.json", "web/yarn.lock", "app.min.js", "dist/main.js", "node_modules/a/b.js"]
)
def test_generated_files(path):
    assert generated(path)


@pytest.mark.parametrize("path", ["src/build_tools.py", "docs/coverage.md", "main.js"])
def test_regular_files(path):
    assert not generated(path)


def test_whole_read_of_a_generated_file_is_blocked(tmp_path):
    decision = guard_reads(read(tmp_path, "uv.lock"), make_context(tmp_path))
    assert decision.action is Action.BLOCK
    assert decision.text == "Read blocked: uv.lock is a generated file. Search it, or read a line range."


def test_ranged_read_passes(tmp_path):
    assert guard_reads(read(tmp_path, "uv.lock", ranged=True), make_context(tmp_path)).action is Action.ALLOW


def test_large_file_is_blocked(tmp_path):
    (tmp_path / "big.txt").write_text("x" * (SIZE_CAP_BYTES + 1), encoding="utf-8")
    (tmp_path / "small.txt").write_text("x", encoding="utf-8")
    context = make_context(tmp_path)
    assert guard_reads(read(tmp_path, "big.txt"), context).action is Action.BLOCK
    assert guard_reads(read(tmp_path, "small.txt"), context).action is Action.ALLOW


@pytest.mark.parametrize(
    ("command", "action"),
    [
        ("cat package-lock.json", Action.BLOCK),
        ("type dist\\app.js", Action.BLOCK),
        ("Get-Content -Path yarn.lock", Action.BLOCK),
        ("Get-Content yarn.lock -TotalCount 20", Action.ALLOW),
        ("cat package-lock.json | grep version", Action.ALLOW),
        ("cat README.md", Action.ALLOW),
    ],
)
def test_shell_reads(tmp_path, command, action):
    assert guard_reads(shell(tmp_path, command), make_context(tmp_path)).action is action
