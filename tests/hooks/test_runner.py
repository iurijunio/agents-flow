import io
import json
from pathlib import Path

from agents_flow.hooks.events import Decision, EventKind
from agents_flow.hooks.runner import main, run


def claude_pre_tool(cwd: Path, command: str = "git push") -> bytes:
    payload = {
        "session_id": "s1",
        "cwd": str(cwd),
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": command},
    }
    return json.dumps(payload).encode("utf-8")


def test_empty_registry_allows_silently(tmp_path):
    output = run("claude", claude_pre_tool(tmp_path), {})
    assert (output.stdout, output.exit_code) == ("", 0)


def test_handler_decision_is_rendered_and_state_saved(tmp_path):
    (tmp_path / ".git").mkdir()

    def gate(event, context):
        context.state.set("seen", event.call.command)
        return Decision.block("DECISION_NEEDED: push")

    output = run("claude", claude_pre_tool(tmp_path / "sub"), {EventKind.PRE_TOOL: (gate,)})
    body = json.loads(output.stdout)["hookSpecificOutput"]
    assert body["permissionDecision"] == "deny"
    state = json.loads((tmp_path / ".agents-flow/state/s1.json").read_text(encoding="utf-8"))
    assert state["values"] == {"seen": "git push"}


def test_ask_degrades_to_block_on_codex(tmp_path):
    raw = claude_pre_tool(tmp_path)
    output = run("codex", raw, {EventKind.PRE_TOOL: (lambda event, context: Decision.ask("push?"),)})
    assert json.loads(output.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_bad_payload_allows_and_logs(tmp_path, caplog):
    assert run("claude", b"{not json").stdout == ""
    assert run("claude", b'{"hook_event_name": "Stop"}').stdout == ""
    assert "payload ignored" in caplog.text


def test_bad_config_allows_and_logs(tmp_path, caplog):
    (tmp_path / ".agents-flow").mkdir()
    (tmp_path / ".agents-flow/config.toml").write_text("format_version = 9\n", encoding="utf-8")
    handlers = {EventKind.PRE_TOOL: (lambda event, context: Decision.block("x"),)}
    assert run("claude", claude_pre_tool(tmp_path), handlers).stdout == ""
    assert "config ignored" in caplog.text


def test_main_reads_stdin_and_writes_stdout(tmp_path):
    stdout = io.BytesIO()
    code = main(["claude"], io.BytesIO(b"\xef\xbb\xbf" + claude_pre_tool(tmp_path, "echo ok")), stdout)
    assert (code, stdout.getvalue()) == (0, b"")


def opencode_edit(cwd: Path) -> bytes:
    payload = {"format": 1, "hook": "tool.before", "sessionID": "s1", "directory": str(cwd)}
    payload |= {"tool": "edit", "input": {"filePath": "a.py"}}
    return json.dumps(payload).encode("utf-8")


def test_remember_is_saved_only_when_the_injection_is_delivered(tmp_path):
    (tmp_path / ".git").mkdir()
    handlers = {EventKind.PRE_TOOL: (lambda event, context: Decision.inject("note", (("seen", True),)),)}
    assert run("opencode", opencode_edit(tmp_path), handlers).stdout == ""
    assert not (tmp_path / ".agents-flow/state/s1.json").exists()
    run("claude", claude_pre_tool(tmp_path), handlers)
    state = json.loads((tmp_path / ".agents-flow/state/s1.json").read_text(encoding="utf-8"))
    assert state["values"] == {"seen": True}


def test_event_carries_the_tool_name(tmp_path):
    seen = []

    def record(event, context):
        seen.append(event.tool)
        return Decision.allow()

    run("codex", claude_pre_tool(tmp_path), {EventKind.PRE_TOOL: (record,)})
    assert seen == ["codex"]
