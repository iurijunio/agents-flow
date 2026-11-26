from pathlib import Path

import pytest

from agents_flow.hooks.events import Action, EventKind, ToolCall, ToolKind
from agents_flow.hooks.state import read_autonomous_requested
from agents_flow.hooks.tracking import HANDLERS
from agents_flow.hooks.tracking.autonomous_run import names_skill, record_request
from tests.hooks.hook_context import make_context, make_event


def requested(root: Path, kind: EventKind, **fields: object) -> bool:
    context = make_context(root)
    assert record_request(make_event(kind, root, **fields), context).action is Action.ALLOW
    return read_autonomous_requested(context.state)


@pytest.mark.parametrize("prompt", ["/autonomous", "run $autonomous now", "@autonomous go"])
def test_prompt_naming_the_skill_sets_the_flag(tmp_path: Path, prompt: str) -> None:
    assert requested(tmp_path, EventKind.PROMPT, text=prompt)


@pytest.mark.parametrize(
    "prompt", ["what is autonomous mode?", "see kit/autonomous/x", "/autonomously", "/autonomous-review"]
)
def test_plain_prompt_leaves_the_flag_unset(tmp_path: Path, prompt: str) -> None:
    assert not requested(tmp_path, EventKind.PROMPT, text=prompt)


@pytest.mark.parametrize(
    "call",
    [
        ToolCall(kind=ToolKind.SKILL, name="Skill", skill="autonomous"),
        ToolCall(kind=ToolKind.READ, name="Read", paths=(r"C:\p\.claude\skills\autonomous\SKILL.md",)),
        ToolCall(kind=ToolKind.SHELL, name="exec_command", command="cat .agents/skills/autonomous/SKILL.md"),
    ],
)
def test_loading_the_skill_sets_the_flag(tmp_path: Path, call: ToolCall) -> None:
    assert requested(tmp_path, EventKind.PRE_TOOL, call=call)


@pytest.mark.parametrize(
    "call",
    [
        ToolCall(kind=ToolKind.SKILL, name="Skill", skill="clarify"),
        ToolCall(kind=ToolKind.READ, name="Read", paths=(".agents/skills/clarify/SKILL.md",)),
        ToolCall(kind=ToolKind.EDIT, name="Edit", paths=(".agents/skills/autonomous/SKILL.md",)),
    ],
)
def test_other_calls_leave_the_flag_unset(tmp_path: Path, call: ToolCall) -> None:
    assert not requested(tmp_path, EventKind.PRE_TOOL, call=call)


def test_names_skill_needs_a_prefix() -> None:
    assert not names_skill("autonomous")


def test_handlers_watch_prompts_and_tool_calls() -> None:
    assert record_request in HANDLERS[EventKind.PROMPT]
    assert record_request in HANDLERS[EventKind.PRE_TOOL]


def test_subagent_read_and_prefixed_path_leave_the_flag_unset(tmp_path: Path) -> None:
    read = ToolCall(kind=ToolKind.READ, name="Read", paths=(".claude/skills/autonomous/SKILL.md",))
    assert not requested(tmp_path, EventKind.PRE_TOOL, call=read, agent="reviewer")
    prefixed = ToolCall(kind=ToolKind.READ, name="Read", paths=("myskills/autonomous/SKILL.md",))
    assert not requested(tmp_path, EventKind.PRE_TOOL, call=prefixed)
