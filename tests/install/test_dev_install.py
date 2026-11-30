import base64
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

from agents_flow.cli import main
from agents_flow.config.paths import DATA_FOLDER, RUNTIME_FOLDER, rules_path, state_folder
from agents_flow.config.test_patterns import to_pattern
from agents_flow.install.dev_install import (
    CONFIG_WRITERS,
    STATE_LINE,
    gitignore_files,
    is_inside_source,
    package_folder,
)
from agents_flow.install.vendor import ENTRY_SCRIPT
from agents_flow.render.targets import RENDERERS
from tests.hooks.conftest import PAYLOADS

LINT_CONFIG = (
    f"format_version = 1\ntest_patterns = ['{to_pattern('make test')}']\n\n"
    '[lint]\npy = "ruff check {path}"\n'
)


def run_hook(target: Path, tool: str, payload: dict) -> str:
    """Pipe one payload through the vendored runner with only the target on the import path."""
    result = subprocess.run(
        [sys.executable, "-E", "-s", str(target / ENTRY_SCRIPT), tool],
        input=json.dumps(payload).encode("utf-8"),
        cwd=target,
        capture_output=True,
        check=True,
        timeout=60,
    )
    return result.stdout.decode("utf-8")


def fixture_payload(tool: str, name: str, target: Path) -> dict:
    payload = json.loads((PAYLOADS / tool / f"{name}.json").read_text(encoding="utf-8"))
    return payload | {"cwd": str(target)}


def test_dev_install_writes_every_tool_config(target: Path):
    for relative in (
        ".claude/settings.json",
        ".codex/hooks.json",
        ".codex/rules/agents-flow.rules",
        "opencode.json",
        ".opencode/plugins/agents-flow/index.ts",
        ".claude/agents/finder.md",
        ".claude/skills/clarify/SKILL.md",
        ".agents/skills/clarify/references/rounds.md",
        "AGENTS.md",
        "CLAUDE.md",
    ):
        assert (target / relative).is_file(), relative
    assert (target / ".gitignore").read_text(encoding="utf-8") == f"{STATE_LINE}\n"


def test_vendored_runner_blocks_tests_in_the_main_agent(target: Path):
    output = json.loads(run_hook(target, "claude", fixture_payload("claude", "pre_tool_bash", target)))
    assert output["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert "verifier" in output["hookSpecificOutput"]["permissionDecisionReason"]


def test_vendored_runner_reads_the_vendored_rules(target: Path):
    payload = fixture_payload("codex", "pre_tool_bash", target)
    payload["tool_input"] = {"command": "git reset --hard HEAD~1"}
    output = json.loads(run_hook(target, "codex", payload))
    assert "branch change or history rewrite" in output["hookSpecificOutput"]["permissionDecisionReason"]


def test_opencode_idle_rejects_once_then_passes(target: Path):
    payload = {"format": 1, "hook": "idle", "sessionID": "s1", "directory": str(target), "agent": "build"}
    subprocess.run(["git", "init", "-q"], cwd=target, check=True, timeout=60)
    (target / "scratch.tmp").write_text("x", encoding="utf-8")
    assert json.loads(run_hook(target, "opencode", payload))["action"] == "block"
    assert run_hook(target, "opencode", payload) == ""
    assert any(state_folder(target).iterdir())


def test_second_dev_install_changes_nothing(target: Path, kit: Path):
    before = {path: path.read_bytes() for path in target.rglob("*") if path.is_file()}
    assert (
        main(["--kit", str(kit), "--target", str(target), "--dev-install", "--python", sys.executable]) == 0
    )
    after = {path: path.read_bytes() for path in target.rglob("*") if path.is_file()}
    assert after == before


def test_dev_install_keeps_existing_instructions(tmp_path: Path, kit: Path, capsys):
    folder = tmp_path / "own"
    folder.mkdir()
    (folder / "CLAUDE.md").write_text("mine\n", encoding="utf-8")
    assert main(["--kit", str(kit), "--target", str(folder), "--dev-install"]) == 0
    assert (folder / "CLAUDE.md").read_text(encoding="utf-8") == "mine\n"
    assert not (folder / "AGENTS.md").exists()
    out = capsys.readouterr().out
    assert out.startswith("Skipped AGENTS.md and CLAUDE.md: the target already has CLAUDE.md\n")


def test_gitignore_line_is_appended_once(tmp_path: Path):
    (tmp_path / ".gitignore").write_text("node_modules/", encoding="utf-8")
    (file,) = gitignore_files(tmp_path)
    assert file.content == f"node_modules/\n{STATE_LINE}\n"
    (tmp_path / ".gitignore").write_text(file.content, encoding="utf-8")
    assert gitignore_files(tmp_path) == []


def test_every_renderer_has_a_config_writer():
    assert set(CONFIG_WRITERS) == set(RENDERERS)


def test_targets_inside_the_source_repository_are_detected(tmp_path: Path):
    assert is_inside_source(package_folder().parent / "scratch")
    assert not is_inside_source(tmp_path)


def opencode_effect(permissions: list[dict], action: str, path: str) -> str:
    """The effect of the last matching rule, as OpenCode applies it (`*` and `?` only)."""
    effect = "none"
    for rule in permissions:
        pattern = "".join(".*" if c == "*" else "." if c == "?" else re.escape(c) for c in rule["resource"])
        if rule["action"] == action and re.fullmatch(pattern, path):
            effect = rule["effect"]
    return effect


def test_secrets_are_denied_and_the_example_stays_readable(target: Path):
    claude = json.loads((target / ".claude/settings.json").read_text(encoding="utf-8"))
    deny = claude["permissions"]["deny"]
    assert "Read(./.env)" in deny
    assert deny.index("Read(./.env.*)") < deny.index("Read(!/.env.example)")
    opencode = json.loads((target / "opencode.json").read_text(encoding="utf-8"))["permissions"]
    assert opencode_effect(opencode, "read", ".env") == "deny"
    assert opencode_effect(opencode, "read", f"{target.as_posix()}/.env.local") == "deny"
    assert opencode_effect(opencode, "read", "config/tls/server.pem") == "deny"
    assert opencode_effect(opencode, "read", ".env.example") == "allow"
    assert opencode_effect(opencode, "read", f"{target.as_posix()}/.env.example") == "allow"


def test_sandbox_config_in_every_tool(target: Path):
    codex = tomllib.loads((target / ".codex/config.toml").read_text(encoding="utf-8"))
    assert codex["sandbox_mode"] == "workspace-write"
    assert codex["approval_policy"] == "on-request"
    assert codex["sandbox_workspace_write"] == {"network_access": False}
    claude = json.loads((target / ".claude/settings.json").read_text(encoding="utf-8"))
    assert claude["permissions"]["defaultMode"] == "acceptEdits"
    assert claude["sandbox"] == {"enabled": True, "autoAllowBashIfSandboxed": True}
    opencode = json.loads((target / "opencode.json").read_text(encoding="utf-8"))["permissions"]
    assert opencode_effect(opencode, "external_directory", "C:/other/*") == "ask"


def test_config_files_are_utf8_without_bom(target: Path):
    for relative in (".claude/settings.json", "opencode.json", ".codex/config.toml", ".codex/hooks.json"):
        assert not (target / relative).read_bytes().startswith(b"\xef\xbb\xbf"), relative


def test_approved_test_and_lint_commands_join_the_safe_commands(tmp_path: Path, kit: Path):
    project = tmp_path / "linted"
    (project / ".agents-flow").mkdir(parents=True)
    (project / ".agents-flow/config.toml").write_text(LINT_CONFIG, encoding="utf-8")
    assert main(["--kit", str(kit), "--target", str(project), "--dev-install"]) == 0
    claude = json.loads((project / ".claude/settings.json").read_text(encoding="utf-8"))
    assert {"Bash(git status *)", "Bash(make test *)", "Bash(ruff check *)"} <= set(
        claude["permissions"]["allow"]
    )
    rules = (project / ".codex/rules/agents-flow.rules").read_text(encoding="utf-8")
    assert 'pattern = ["ruff", "check"],\n    decision = "allow",' in rules


def test_bad_project_config_fails_the_install(tmp_path: Path, kit: Path, capsys):
    project = tmp_path / "broken"
    (project / ".agents-flow").mkdir(parents=True)
    (project / ".agents-flow/config.toml").write_text("format_version = 9\n", encoding="utf-8")
    assert main(["--kit", str(kit), "--target", str(project), "--dev-install"]) == 1
    assert "format_version 9 is not supported" in capsys.readouterr().err


def test_skill_launcher_runs_the_vendored_script(target: Path):
    for skills in (".claude/skills", ".agents/skills"):
        result = subprocess.run(
            [sys.executable, "-E", "-s", f"{skills}/tracker/scripts/work.py", "--help"],
            cwd=target,
            capture_output=True,
            check=False,
            timeout=60,
        )
        assert result.returncode == 0, result.stderr.decode("utf-8")
    assert (target / ".agents-flow/rules/migrations.md").is_file()


def test_runtime_layout_after_dev_install(target: Path):
    runtime = target / RUNTIME_FOLDER
    assert (runtime / "run.py").is_file()
    assert (runtime / "agents_flow/hooks/runner.py").is_file()
    assert rules_path(target).is_file()
    assert not (target / DATA_FOLDER / "hooks").exists()
    assert not (runtime / "agents_flow/render").exists()
    assert not (runtime / "agents_flow/definitions").exists()


def hook_commands(target: Path) -> list[str]:
    """Every hook command of the Claude and Codex configs, Codex `commandWindows` decoded."""
    commands = []
    for relative in (".claude/settings.json", ".codex/hooks.json"):
        events = json.loads((target / relative).read_text(encoding="utf-8"))["hooks"]
        hooks = [hook for groups in events.values() for group in groups for hook in group["hooks"]]
        commands += [hook["command"] for hook in hooks]
        encoded = [hook["commandWindows"].rsplit(" ", 1)[1] for hook in hooks if "commandWindows" in hook]
        commands += [base64.b64decode(text).decode("utf-16-le") for text in encoded]
    return commands


def test_every_caller_points_to_the_runtime(target: Path):
    runtime = f"{DATA_FOLDER}/runtime"
    commands = hook_commands(target)
    assert commands and all(f"{runtime}/run.py" in command.replace("\\", "/") for command in commands)
    plugin = (target / ".opencode/plugins/agents-flow/index.ts").read_text(encoding="utf-8")
    assert f'const ENTRY_SCRIPT = "{runtime}/run.py"' in plugin
    launchers = [*target.glob(".claude/skills/*/scripts/*.py"), *target.glob(".agents/skills/*/scripts/*.py")]
    assert launchers and all(f'"{runtime}"' in path.read_text(encoding="utf-8") for path in launchers)


def install_with_config(tmp_path: Path, kit: Path, text: str, *extra: str) -> tuple[Path, int]:
    project = tmp_path / "configured"
    (project / ".agents-flow").mkdir(parents=True)
    (project / ".agents-flow/config.toml").write_text(text, encoding="utf-8")
    return project, main(["--kit", str(kit), "--target", str(project), "--dev-install", *extra])


def test_rule_off_is_in_no_tool_config(tmp_path: Path, kit: Path):
    project, code = install_with_config(tmp_path, kit, '[permissions]\noff = ["delete"]\n')
    assert code == 0
    claude = json.loads((project / ".claude/settings.json").read_text(encoding="utf-8"))
    assert "Bash(rm *)" not in claude["permissions"]["ask"]
    assert '"rm"' not in (project / ".codex/rules/agents-flow.rules").read_text(encoding="utf-8")
    assert "rm *" not in (project / "opencode.json").read_text(encoding="utf-8")


def test_force_push_off_fails_with_its_line(tmp_path: Path, kit: Path, capsys):
    _, code = install_with_config(tmp_path, kit, 'format_version = 1\n[permissions]\noff = ["force-push"]\n')
    assert code == 1
    assert "line 3: [permissions] off: 'force-push' cannot be turned off" in capsys.readouterr().err


def test_safe_launchers_use_the_install_python(tmp_path: Path, kit: Path):
    project, code = install_with_config(tmp_path, kit, "", "--tools", "claude", "--python", "python3")
    assert code == 0
    allow = json.loads((project / ".claude/settings.json").read_text(encoding="utf-8"))["permissions"][
        "allow"
    ]
    assert "Bash(python3 .claude/skills/tracker/scripts/work.py *)" in allow
    assert not any(".agents/" in pattern for pattern in allow)
