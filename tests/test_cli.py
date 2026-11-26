from pathlib import Path

import pytest

from agents_flow.cli import EXIT_INVALID, main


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
