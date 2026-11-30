"""`run_status`: versions and drift."""

from pathlib import Path

from agents_flow.install.manifest import Machine, machine_text
from tests.install.commands.conftest import Runner, commit_all


def test_status_not_installed(runner: Runner) -> None:
    assert runner.status() == 1
    assert runner.lines[0].startswith("not installed")


def test_status_flags_another_machine_and_update_fixes_it(runner: Runner, project: Path) -> None:
    assert runner.install("--yes") == 0
    machine = project / ".agents-flow" / "state" / "machine.json"
    machine.write_text(machine_text(Machine("/other/python", "/other/root")), encoding="utf-8")
    assert runner.status() == 1
    assert "another machine: python_path differs; run update" in runner.lines
    assert runner.install("--yes", "--force") == 0
    status = runner.status()
    assert not any(line.startswith("another machine") for line in runner.lines)
    assert status in (0, 1)


def test_jsonc_is_manual_until_snippet_added(runner: Runner, project: Path) -> None:
    config = project / "opencode.jsonc"
    config.write_text('{\n  // mine\n  "theme": "dark"\n}\n', encoding="utf-8")
    commit_all(project)
    before = config.read_bytes()
    assert runner.install("--yes", tools=("opencode",)) == 0
    assert config.read_bytes() == before
    assert any(line.startswith("manual   opencode.jsonc") for line in runner.lines)
    runner.status()
    assert any(line.startswith("manual snippet missing in opencode.jsonc") for line in runner.lines)


def test_status_names_bad_config_key(runner: Runner, project: Path) -> None:
    assert runner.install("--yes") == 0
    config = project / ".agents-flow" / "config.toml"
    config.write_text('[permissions]\noff = ["force-push"]\n', encoding="utf-8")
    assert runner.status() == 1
    assert any(line.startswith("config: line 2") for line in runner.lines)
