"""Tool detection and the Python check."""

from pathlib import Path

from agents_flow.install.commands.detect import detect_tools, python_problem


def test_folders_and_path(tmp_path: Path) -> None:
    (tmp_path / ".claude").mkdir()
    (tmp_path / "opencode.json").write_text("{}", encoding="utf-8")
    assert detect_tools(tmp_path, lambda _name: None) == ("claude", "opencode")
    on_path = detect_tools(tmp_path, lambda name: name if name == "codex" else None)
    assert on_path == ("claude", "codex", "opencode")


def test_python_problem() -> None:
    assert python_problem((3, 11)) is None
    assert python_problem((3, 10)) == "Python 3.11 or newer is required; this is 3.10"
