from pathlib import Path

from agents_flow.config.model import DEFAULT_SEARCH_LINE_CAP as SEARCH_LINE_CAP
from agents_flow.config.model import Config
from agents_flow.hooks.events import Action, ToolCall, ToolKind
from agents_flow.hooks.output.search_cap import cap_search
from tests.hooks.hook_context import make_context, post_tool

MATCHES = "\n".join(f"src/a.py:{n}: match" for n in range(SEARCH_LINE_CAP + 10))


def test_long_search_tool_output_is_capped(tmp_path: Path) -> None:
    call = ToolCall(kind=ToolKind.SEARCH, name="Grep", output=MATCHES)
    decision = cap_search(post_tool(tmp_path, call), make_context(tmp_path))
    lines = decision.text.splitlines()
    assert decision.action is Action.REPLACE_OUTPUT
    assert len(lines) == SEARCH_LINE_CAP + 1
    assert f"{SEARCH_LINE_CAP} of {SEARCH_LINE_CAP + 10} lines" in lines[-1]


def test_shell_search_is_capped(tmp_path: Path) -> None:
    call = ToolCall(kind=ToolKind.SHELL, name="Bash", command="rg match", output=MATCHES)
    assert cap_search(post_tool(tmp_path, call), make_context(tmp_path)).action is Action.REPLACE_OUTPUT


def test_short_search_and_other_commands_pass(tmp_path: Path) -> None:
    context = make_context(tmp_path)
    short = ToolCall(kind=ToolKind.SEARCH, name="Grep", output="a\nb")
    other = ToolCall(kind=ToolKind.SHELL, name="Bash", command="pytest", output=MATCHES)
    assert cap_search(post_tool(tmp_path, short), context).action is Action.ALLOW
    assert cap_search(post_tool(tmp_path, other), context).action is Action.ALLOW


def test_line_cap_comes_from_the_config(tmp_path: Path) -> None:
    call = ToolCall(kind=ToolKind.SEARCH, name="Grep", output="a\nb\nc")
    decision = cap_search(post_tool(tmp_path, call), make_context(tmp_path, Config(search_line_cap=2)))
    assert decision.text.splitlines()[:2] == ["a", "b"]
