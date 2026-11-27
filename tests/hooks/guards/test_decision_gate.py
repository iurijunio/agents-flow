import json

import pytest

from agents_flow.config.model import Config
from agents_flow.hooks.events import Action, EventKind, ToolCall, ToolKind
from agents_flow.hooks.guards import HANDLERS as GUARD_HANDLERS
from agents_flow.hooks.guards.decision_gate import gate_decisions
from agents_flow.hooks.runner import run
from tests.hooks.context.work_text import WORK, write_work
from tests.hooks.hook_context import make_context, make_event


@pytest.fixture(autouse=True)
def rules(vendored_rules):
    return vendored_rules


def shell(root, command):
    return make_event(EventKind.PRE_TOOL, root, call=ToolCall(ToolKind.SHELL, "Bash", command=command))


def edit(root, *paths, deleted=()):
    call = ToolCall(ToolKind.EDIT, "apply_patch", paths=paths, deleted=deleted)
    return make_event(EventKind.PRE_TOOL, root, call=call)


def finished_work_file(root):
    (root / "docs" / "work").mkdir(parents=True)
    (root / "docs" / "work" / "s1-login.md").write_text("x", encoding="utf-8")
    history = "- 2026-11-26 — Stage 1: login — abc1234 — s1-login.md\n"
    (root / "docs" / "history.md").write_text(history, encoding="utf-8")


@pytest.mark.parametrize(
    ("command", "what"),
    [
        ("git push origin main", "git push"),
        ("git -C repo push", "git push"),
        ("npm install left-pad", "package install"),
        ("python -m pip install requests", "package install"),
        ("uv add httpx", "package install"),
        ("cd src && rm -rf build", "file or folder delete"),
        ("Remove-Item -Recurse old", "file or folder delete"),
        ("git rm old.py", "file or folder delete"),
        ("git push origin main --force", "git force push"),
        ("npx some-tool", "package install"),
        ("python -c \"import shutil; shutil.rmtree('x')\"", "file or folder delete"),
        ("git reset --hard HEAD~1", "branch change or history rewrite"),
        ("git rebase main", "branch change or history rewrite"),
    ],
)
def test_d2_commands_ask_the_user(tmp_path, command, what):
    decision = gate_decisions(shell(tmp_path, command), make_context(tmp_path))
    assert decision.action is Action.ASK
    assert decision.text.startswith(f"DECISION_NEEDED: {what}.")


@pytest.mark.parametrize(
    "command", ["git status", "pytest -q", "npm run build", "echo rm", "git commit -m push", "git -C rm log"]
)
def test_other_commands_pass(tmp_path, command):
    assert gate_decisions(shell(tmp_path, command), make_context(tmp_path)).action is Action.ALLOW


def test_finished_work_file_may_be_deleted(tmp_path):
    finished_work_file(tmp_path)
    context = make_context(tmp_path)
    assert gate_decisions(shell(tmp_path, "rm docs/work/s1-login.md"), context).action is Action.ALLOW
    assert gate_decisions(edit(tmp_path, deleted=("docs/work/s1-login.md",)), context).action is Action.ALLOW


def test_finished_file_does_not_cover_other_deletes(tmp_path):
    finished_work_file(tmp_path)
    command = "rm docs/work/s1-login.md && rm src/a.py"
    assert gate_decisions(shell(tmp_path, command), make_context(tmp_path)).action is Action.ASK


@pytest.mark.parametrize(
    "path", ["migrations/0002_add.py", "db/migrate/20261126_users.rb", "prisma/migrations/x/migration.sql"]
)
def test_migration_edits_ask(tmp_path, path):
    decision = gate_decisions(edit(tmp_path, path), make_context(tmp_path))
    assert decision.text.startswith("DECISION_NEEDED: migration.")


def test_active_work_file_delete_asks(tmp_path):
    finished_work_file(tmp_path)
    (tmp_path / "docs" / "work" / "s2-pay.md").write_text("x", encoding="utf-8")
    decision = gate_decisions(shell(tmp_path, "rm docs/work/s2-pay.md"), make_context(tmp_path))
    assert decision.action is Action.ASK


def test_patch_delete_asks(tmp_path):
    decision = gate_decisions(edit(tmp_path, "src/a.py", deleted=("src/a.py",)), make_context(tmp_path))
    assert decision.text.startswith("DECISION_NEEDED: file delete.")


@pytest.mark.parametrize(("path", "action"), [("api/schema.json", Action.ASK), ("src/a.py", Action.ALLOW)])
def test_contract_paths_ask(tmp_path, path, action):
    config = Config(contract_paths=("api/", "*.proto"))
    assert gate_decisions(edit(tmp_path, path), make_context(tmp_path, config)).action is action


def test_contract_glob_matches(tmp_path):
    config = Config(contract_paths=("proto/*.proto",))
    decision = gate_decisions(edit(tmp_path, "proto/user.proto"), make_context(tmp_path, config))
    assert decision.text.startswith("DECISION_NEEDED: contract change.")


def test_work_file_name_must_be_a_whole_word_in_history(tmp_path):
    (tmp_path / "docs" / "work").mkdir(parents=True)
    (tmp_path / "docs" / "history.md").write_text("- login-s1.md done; s1.mdx\n", encoding="utf-8")
    context = make_context(tmp_path)
    assert gate_decisions(shell(tmp_path, "rm docs/work/s1.md"), context).action is Action.ASK
    assert gate_decisions(shell(tmp_path, "rm docs/work/login-s1.md"), context).action is Action.ALLOW


def test_other_events_pass(tmp_path):
    event = make_event(
        EventKind.POST_TOOL, tmp_path, call=ToolCall(ToolKind.SHELL, "Bash", command="git push")
    )
    assert gate_decisions(event, make_context(tmp_path)).action is Action.ALLOW


def test_missing_rules_keep_the_shell_only_checks(tmp_path, rules, caplog):
    rules.unlink()
    context = make_context(tmp_path)
    assert gate_decisions(shell(tmp_path, "npm install x"), context).action is Action.ALLOW
    assert gate_decisions(shell(tmp_path, "npx tool"), context).action is Action.ASK
    assert "permission rules ignored" in caplog.text


def autonomous_work(root):
    write_work(root, text=WORK.replace("## Goal\n", "## Goal\nMode: autonomous\n"))


def test_autonomous_run_denies_with_park_text(tmp_path):
    autonomous_work(tmp_path)
    decision = gate_decisions(shell(tmp_path, "git push origin main"), make_context(tmp_path))
    assert decision.action is Action.BLOCK
    assert "park this task: git push" in decision.text


def test_autonomous_claude_push_gets_deny_not_ask(tmp_path):
    (tmp_path / ".git").mkdir()
    autonomous_work(tmp_path)
    payload = {"session_id": "s1", "cwd": str(tmp_path), "hook_event_name": "PreToolUse"}
    payload |= {"tool_name": "Bash", "tool_input": {"command": "git push"}}
    output = run("claude", json.dumps(payload).encode("utf-8"), GUARD_HANDLERS)
    body = json.loads(output.stdout)["hookSpecificOutput"]
    assert body["permissionDecision"] == "deny"
    assert "park this task" in body["permissionDecisionReason"]


def test_autonomous_run_allows_other_commands(tmp_path):
    autonomous_work(tmp_path)
    assert gate_decisions(shell(tmp_path, "git status"), make_context(tmp_path)).action is Action.ALLOW


def test_interactive_work_file_still_asks(tmp_path):
    write_work(tmp_path)
    assert gate_decisions(shell(tmp_path, "git push"), make_context(tmp_path)).action is Action.ASK
