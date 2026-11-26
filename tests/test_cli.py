import shutil
from pathlib import Path

import pytest

from agents_flow.cli import EXIT_INVALID, main
from agents_flow.install.dev_install import package_folder
from tests.hooks.conftest import RULES_FIXTURE


def test_main_renders_all_tools(fixture_kit: Path, tmp_path: Path, capsys):
    assert main(["--kit", str(fixture_kit), "--target", str(tmp_path)]) == 0
    written = sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*") if path.is_file())
    assert written == [
        ".claude/agents/builder.md",
        ".claude/agents/finder.md",
        ".codex/agents/builder.toml",
        ".codex/agents/finder.toml",
        ".opencode/agents/builder.md",
        ".opencode/agents/finder.md",
    ]
    assert "Rendered 6 files" in capsys.readouterr().out


def test_main_renders_selected_tools(fixture_kit: Path, tmp_path: Path):
    assert main(["--kit", str(fixture_kit), "--target", str(tmp_path), "--tools", "codex"]) == 0
    names = sorted(path.name for path in (tmp_path / ".codex/agents").iterdir())
    assert names == ["builder.toml", "finder.toml"]
    assert not (tmp_path / ".claude").exists()


def test_main_reports_validation_errors(temp_kit, tmp_path: Path, capsys):
    temp_kit("broken", "no fences\n")
    target = tmp_path / "target"
    assert main(["--kit", str(tmp_path), "--target", str(target)]) == EXIT_INVALID
    error = capsys.readouterr().err
    assert error.startswith("Invalid agent definitions:\n- ")
    assert "broken.md: file must start" in error
    assert not target.exists()


def test_main_rejects_unknown_tool(fixture_kit: Path, tmp_path: Path):
    with pytest.raises(SystemExit):
        main(["--kit", str(fixture_kit), "--target", str(tmp_path), "--tools", "claude,cursor"])


def test_dev_install_refuses_the_source_repository(fixture_kit: Path, capsys):
    target = package_folder().parent / "scratch-install"
    assert main(["--kit", str(fixture_kit), "--target", str(target), "--dev-install"]) == EXIT_INVALID
    assert "inside the agents-flow repository" in capsys.readouterr().err
    assert not target.exists()


def test_dev_install_reports_missing_rules(fixture_kit: Path, tmp_path: Path, capsys):
    assert main(["--kit", str(fixture_kit), "--target", str(tmp_path), "--dev-install"]) == EXIT_INVALID
    assert capsys.readouterr().err.startswith("Dev install failed:\n- ")
    assert not any(tmp_path.iterdir())


def test_dev_install_reports_a_bad_tool_config(fixture_kit: Path, tmp_path: Path, capsys):
    kit = tmp_path / "kit"
    shutil.copytree(fixture_kit, kit)
    (kit / "permissions").mkdir()
    shutil.copyfile(RULES_FIXTURE, kit / "permissions" / "rules.toml")
    target = tmp_path / "project"
    target.mkdir()
    (target / "opencode.json").write_text("[]", encoding="utf-8")
    assert main(["--kit", str(kit), "--target", str(target), "--dev-install"]) == EXIT_INVALID
    assert "opencode.json: must hold a JSON object" in capsys.readouterr().err
