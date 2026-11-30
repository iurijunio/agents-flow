"""Printed plan lines."""

from agents_flow.install.commands.plan_text import plan_lines
from agents_flow.install.plan.actions import (
    CHANGE,
    CONFLICT,
    CREATE,
    MANUAL,
    REMOVE_BY_HAND,
    SKIP,
    USER_KEPT,
    Action,
    Plan,
)


def test_plan_lines_skip_skips_and_count() -> None:
    conflict = Action(
        CONFLICT, ".claude/settings.json", "false", "true", note=USER_KEPT, pointer="/sandbox/enabled"
    )
    plan = Plan(
        (
            Action(CREATE, ".claude/agents/a.md"),
            Action(SKIP, "x"),
            Action(CHANGE, "AGENTS.md", "a", "b", "-a\n+b"),
            conflict,
            Action(MANUAL, "opencode.jsonc", detail='{"a": 1}'),
        )
    )
    lines = plan_lines(plan)
    assert lines[0] == "create   .claude/agents/a.md [claude]"
    assert "    +b" in lines
    assert any("yours false, kit true" in line and "keeps your value" in line for line in lines)
    assert '    {"a": 1}' in lines
    assert lines[-1] == "Plan: 1 create, 1 change, 1 conflict, 1 manual."


def test_empty_plan() -> None:
    assert plan_lines(Plan(())) == ["Plan: nothing to do."]


def test_manual_removal_says_remove() -> None:
    plan = Plan((Action(MANUAL, ".husky/pre-commit", detail="python x || exit 1", note=REMOVE_BY_HAND),))
    assert plan_lines(plan)[1:3] == ["  remove this by hand:", "    python x || exit 1"]
