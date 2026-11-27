import json

import pytest

from agents_flow.hooks.context import HANDLERS
from agents_flow.hooks.context.path_rules import INJECTED_KEY, MAX_LINES, inject_path_rules
from agents_flow.hooks.events import CLAUDE, OPENCODE, Action, Decision, EventKind, ToolCall, ToolKind
from agents_flow.hooks.runner import run
from tests.hooks.context.rule_files import (
    MIGRATIONS_BODY,
    write_constitution,
    write_migrations_rule,
    write_rule,
)
from tests.hooks.hook_context import make_context, make_event


def codex(root, event_name, **fields):
    payload = {"session_id": "thr_1", "cwd": str(root), "hook_event_name": event_name, **fields}
    return json.dumps(payload).encode("utf-8")


def codex_patch(root, path):
    patch = f"*** Begin Patch\n*** Update File: {path}\n@@\n-a\n+b\n*** End Patch\n"
    return codex(root, "PreToolUse", tool_name="apply_patch", tool_input={"command": patch})


def context_of(output):
    return json.loads(output.stdout)["hookSpecificOutput"]["additionalContext"] if output.stdout else ""


@pytest.fixture
def project(tmp_path):
    (tmp_path / ".git").mkdir()
    return tmp_path


def test_codex_edit_injects_the_rule_once(project):
    write_migrations_rule(project)
    first = run("codex", codex_patch(project, "db/migrations/0002.sql"), HANDLERS)
    second = run("codex", codex_patch(project, "db/migrations/0002.sql"), HANDLERS)
    assert MIGRATIONS_BODY in context_of(first)
    assert second.stdout == ""


def test_rule_injects_again_after_compaction(project):
    write_migrations_rule(project)
    run("codex", codex_patch(project, "db/migrations/0002.sql"), HANDLERS)
    run("codex", codex(project, "SessionStart", source="compact"), HANDLERS)
    again = run("codex", codex_patch(project, "db/migrations/0003.sql"), HANDLERS)
    assert MIGRATIONS_BODY in context_of(again)


def test_resume_does_not_reset(project):
    write_migrations_rule(project)
    run("codex", codex_patch(project, "db/migrations/0002.sql"), HANDLERS)
    run("codex", codex(project, "SessionStart", source="resume"), HANDLERS)
    assert run("codex", codex_patch(project, "db/migrations/0003.sql"), HANDLERS).stdout == ""


def test_constitution_article_on_edit(project):
    write_constitution(project)
    output = run("codex", codex_patch(project, "src/db/user.py"), HANDLERS)
    assert (
        context_of(output) == "Constitution **C2** Queries go through the repository layer — check: reviewer"
    )


def test_blocked_call_leaves_the_rule_for_the_next_call(project):
    write_migrations_rule(project)

    def gate(event, context):
        return Decision.block("DECISION_NEEDED: migration")

    blocked = run(
        "codex",
        codex_patch(project, "db/migrations/0002.sql"),
        {EventKind.PRE_TOOL: (gate, inject_path_rules)},
    )
    assert "DECISION_NEEDED" in blocked.stdout
    assert MIGRATIONS_BODY in context_of(
        run("codex", codex_patch(project, "db/migrations/0002.sql"), HANDLERS)
    )


def claude_edit(root):
    call = ToolCall(ToolKind.EDIT, "Edit", paths=("src/db/user.py",))
    return make_event(EventKind.PRE_TOOL, root, call=call, tool=CLAUDE)


def test_claude_edit_gets_articles_but_no_rules(tmp_path):
    write_rule(tmp_path, "db", ["src/db/**"], "Rule body.")
    write_constitution(tmp_path)
    decision = inject_path_rules(claude_edit(tmp_path), make_context(tmp_path))
    assert decision.action is Action.INJECT
    assert "Rule body." not in decision.text
    assert "**C2**" in decision.text


def opencode_call(root, kind, name, failed=None, tool=OPENCODE):
    call = ToolCall(kind, name, paths=(str(root / "db" / "migrations" / "1.sql"),), failed=failed)
    return make_event(EventKind.POST_TOOL, root, call=call, tool=tool)


def test_opencode_read_appends_the_rule(tmp_path):
    write_migrations_rule(tmp_path)
    decision = inject_path_rules(opencode_call(tmp_path, ToolKind.READ, "read"), make_context(tmp_path))
    assert MIGRATIONS_BODY in decision.text
    assert decision.remember[0][0] == INJECTED_KEY


@pytest.mark.parametrize(
    ("kind", "failed", "tool"),
    [(ToolKind.READ, True, OPENCODE), (ToolKind.READ, None, CLAUDE), (ToolKind.SEARCH, None, OPENCODE)],
)
def test_other_post_tool_calls_inject_nothing(tmp_path, kind, failed, tool):
    write_migrations_rule(tmp_path)
    decision = inject_path_rules(opencode_call(tmp_path, kind, "read", failed, tool), make_context(tmp_path))
    assert decision.action is Action.ALLOW


def test_injection_is_capped(tmp_path):
    long_body = "\n".join(f"line {index}" for index in range(MAX_LINES - 1))
    write_rule(tmp_path, "a-long", ["db/**"], long_body)
    write_migrations_rule(tmp_path)
    context = make_context(tmp_path)
    decision = inject_path_rules(opencode_call(tmp_path, ToolKind.READ, "read"), context)
    assert len(decision.text.splitlines()) == MAX_LINES
    assert decision.remember == ((INJECTED_KEY, ["rule:a-long"]),)
    context.state.set(INJECTED_KEY, ["rule:a-long"])
    later = inject_path_rules(opencode_call(tmp_path, ToolKind.READ, "read"), context)
    assert MIGRATIONS_BODY in later.text


def test_pre_compact_resets(tmp_path):
    context = make_context(tmp_path)
    context.state.set(INJECTED_KEY, ["rule:migrations"])
    for kind, handler in ((EventKind.PRE_COMPACT, HANDLERS[EventKind.PRE_COMPACT][0]),):
        handler(make_event(kind, tmp_path), context)
    assert context.state.get(INJECTED_KEY) == []


def test_corrupt_state_counts_as_nothing_injected(tmp_path):
    write_migrations_rule(tmp_path)
    context = make_context(tmp_path)
    context.state.set(INJECTED_KEY, "bad")
    decision = inject_path_rules(opencode_call(tmp_path, ToolKind.READ, "read"), context)
    assert decision.remember == ((INJECTED_KEY, ["rule:migrations"]),)
