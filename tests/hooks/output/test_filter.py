from pathlib import Path

import pytest

from agents_flow.config.model import DEFAULT_FILTER_LINE_CAP as FILTER_LINE_CAP
from agents_flow.config.model import Config
from agents_flow.hooks.events import Action, ToolCall, ToolKind
from agents_flow.hooks.output import filter as output_filter
from agents_flow.hooks.output.filter import compact, filter_output, important_lines
from agents_flow.hooks.output.rules import KEPT_LINE_CAP, READ_LINE_CAP
from tests.hooks.hook_context import make_context, post_tool

NOISE = [f"tests/test_{n}.py ." for n in range(FILTER_LINE_CAP)]
OUTPUT = "\n".join([*NOISE, "FAILED tests/test_3.py::t - assert 1", "=== 1 failed, 59 passed ==="])


def shell(command: str = "pytest -q", output: str = OUTPUT) -> ToolCall:
    return ToolCall(kind=ToolKind.SHELL, name="Bash", command=command, output=output)


def test_long_output_is_replaced_with_errors_summary_and_log(tmp_path: Path) -> None:
    decision = filter_output(post_tool(tmp_path, shell()), make_context(tmp_path))
    assert decision.action is Action.REPLACE_OUTPUT
    assert "FAILED tests/test_3.py::t" in decision.text
    assert decision.text.endswith("=== 1 failed, 59 passed ===")
    assert "tests/test_10.py ." not in decision.text
    log = decision.text.splitlines()[0].split("Full log: ")[1]
    assert log.startswith(".agents-flow/state/logs/")
    assert (tmp_path / log).read_text(encoding="utf-8") == OUTPUT


def test_same_output_gives_the_same_text(tmp_path: Path) -> None:
    context = make_context(tmp_path)
    first = filter_output(post_tool(tmp_path, shell()), context)
    assert filter_output(post_tool(tmp_path, shell()), context).text == first.text


def test_short_output_passes(tmp_path: Path) -> None:
    call = shell(output="ok")
    assert filter_output(post_tool(tmp_path, call), make_context(tmp_path)).action is Action.ALLOW


def test_search_and_other_tools_are_left_to_others(tmp_path: Path) -> None:
    context = make_context(tmp_path)
    assert filter_output(post_tool(tmp_path, shell(command="rg x")), context).action is Action.ALLOW
    read = ToolCall(kind=ToolKind.READ, name="Read", output=OUTPUT)
    assert filter_output(post_tool(tmp_path, read), context).action is Action.ALLOW


def test_log_write_failure_keeps_the_output(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*args: object) -> Path:
        raise OSError("disk full")

    monkeypatch.setattr(output_filter, "write_log", fail)
    assert filter_output(post_tool(tmp_path, shell()), make_context(tmp_path)).action is Action.ALLOW


def test_important_lines_are_unique_and_capped() -> None:
    lines = ["error a", "error a", *(f"error {n}" for n in range(KEPT_LINE_CAP + 5))]
    kept = important_lines(lines)
    assert kept[:2] == ["error a", "error 0"]
    assert len(kept) == KEPT_LINE_CAP


def test_compact_header_has_the_counts() -> None:
    assert compact(["error x", "done"], Path("logs/a.log")).splitlines()[0] == (
        "[agents-flow] Output filtered: 2 lines, 1 error lines kept. Full log: logs/a.log"
    )


def test_line_cap_comes_from_the_config(tmp_path: Path) -> None:
    context = make_context(tmp_path, Config(filter_line_cap=FILTER_LINE_CAP + 10))
    assert filter_output(post_tool(tmp_path, shell()), context).action is Action.ALLOW


def test_file_read_passes_up_to_the_read_cap(tmp_path: Path) -> None:
    text = "\n".join(f"line {n}" for n in range(READ_LINE_CAP))
    call = shell("Get-Content .agents/skills/x/SKILL.md", text)
    assert filter_output(post_tool(tmp_path, call), make_context(tmp_path)).action is Action.ALLOW


def test_file_read_over_the_read_cap_is_filtered(tmp_path: Path) -> None:
    text = "\n".join(f"line {n}" for n in range(READ_LINE_CAP + 1))
    call = shell("cat big.md", text)
    assert filter_output(post_tool(tmp_path, call), make_context(tmp_path)).action is Action.REPLACE_OUTPUT
