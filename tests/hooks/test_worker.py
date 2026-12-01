import io
import json
import subprocess
import sys
from pathlib import Path

from agents_flow.hooks import worker
from agents_flow.hooks.runner import main, run


def opencode_payload(cwd: Path, command: str) -> str:
    payload = {"format": 1, "hook": "tool.before", "sessionID": "s1", "directory": str(cwd)}
    payload |= {"tool": "bash", "input": {"command": command}}
    return json.dumps(payload)


def request(ident: str, payload: str, tool: str = "opencode") -> bytes:
    return json.dumps({"id": ident, "tool": tool, "payload": payload}).encode("utf-8") + b"\n"


def serve_lines(lines: bytes, run_hook=run) -> tuple[int, dict[str, str]]:
    stdout = io.BytesIO()
    code = worker.serve(io.BytesIO(lines), stdout, run_hook)
    replies = [json.loads(line) for line in stdout.getvalue().splitlines()]
    return code, {reply["id"]: reply["reply"] for reply in replies}


def single_shot(payload: str) -> str:
    stdout = io.BytesIO()
    main(["opencode"], io.BytesIO(payload.encode("utf-8")), stdout)
    return stdout.getvalue().decode("utf-8")


def git_project(tmp_path: Path) -> Path:
    (tmp_path / ".git").mkdir()
    return tmp_path


def test_replies_pair_by_id_and_match_single_shot(tmp_path):
    root = git_project(tmp_path)
    payloads = {"a": opencode_payload(root, "git push --force"), "b": opencode_payload(root, "echo ok")}
    code, replies = serve_lines(b"".join(request(ident, body) for ident, body in payloads.items()))
    assert code == 0
    assert replies == {ident: single_shot(body) for ident, body in payloads.items()}
    assert json.loads(replies["a"])["action"] == "block"


def test_malformed_lines_get_empty_replies_and_the_worker_goes_on(tmp_path, caplog):
    good = request("ok", opencode_payload(git_project(tmp_path), "echo ok"))
    bad = [b"{not json\n", b'{"id": "x1"}\n', b'{"id": "x2", "tool": "vim", "payload": "{}"}\n', b"[1]\n"]
    code, replies = serve_lines(b"\n".join(bad) + good)
    assert code == 0
    assert replies == {"": "", "x1": "", "x2": "", "ok": ""}
    assert "worker request ignored" in caplog.text


def test_exception_in_one_hook_is_isolated(tmp_path, caplog):
    root = git_project(tmp_path)

    def flaky(tool, raw):
        if b"boom" in raw:
            raise RuntimeError("boom")
        return run(tool, raw)

    push = opencode_payload(root, "git push --force")
    _, replies = serve_lines(request("1", opencode_payload(root, "boom")) + request("2", push), flaky)
    assert replies["1"] == ""
    assert replies["2"] == single_shot(push)
    assert "worker request '1' failed" in caplog.text


def test_hook_prints_go_to_stderr_not_to_the_protocol(capsys):
    def noisy(tool, raw):
        print("stray")
        return run(tool, raw)

    _, replies = serve_lines(request("1", "{}"), noisy)
    assert replies == {"1": ""}
    assert "stray" in capsys.readouterr().err


def test_main_worker_flag_exits_zero_on_eof():
    assert main(["--worker"], io.BytesIO(b""), io.BytesIO()) == 0


def test_worker_process_serves_until_eof(tmp_path):
    payload = opencode_payload(git_project(tmp_path), "git push --force")
    lines = request("1", payload) + b"\n" + request("2", payload)
    command = [sys.executable, "-m", "agents_flow.hooks.runner", "--worker"]
    done = subprocess.run(command, input=lines, capture_output=True, timeout=60, check=False)
    replies = [json.loads(line) for line in done.stdout.splitlines()]
    assert done.returncode == 0
    assert [reply["id"] for reply in replies] == ["1", "2"]
    assert all(reply["reply"] == single_shot(payload) for reply in replies)
