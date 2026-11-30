"""Quality command: `scan` on disk files and `pre-commit` on staged content."""

from agents_flow.hooks.quality.cli import EXIT_CLEAN, EXIT_FINDINGS, EXIT_USAGE, main
from tests.hooks.quality.project_repo import function_text, git


def test_scan_reports_and_exits_one(project, monkeypatch, capsys):
    project.write("app.py", function_text("long", 45))
    monkeypatch.chdir(project.root)
    assert main(["scan", "app.py"]) == EXIT_FINDINGS
    assert "app.py:1 function-lines (45 > 40) long" in capsys.readouterr().out


def test_scan_clean_file_exits_zero(project, monkeypatch):
    project.write("app.py", function_text("short", 5))
    monkeypatch.chdir(project.root)
    assert main(["scan", str(project.root / "app.py")]) == EXIT_CLEAN


def test_pre_commit_checks_staged_content_not_the_working_copy(project, monkeypatch, capsys):
    project.write("app.py", function_text("long", 45))
    git(project.root, "add", "app.py")
    project.write("app.py", function_text("short", 5))
    monkeypatch.chdir(project.root)
    assert main(["pre-commit"]) == EXIT_FINDINGS
    assert "app.py:1 function-lines" in capsys.readouterr().err


def test_bad_config_is_a_usage_error(project, monkeypatch):
    project.write(".agents-flow/config.toml", "[quality]\nnope = 1\n")
    monkeypatch.chdir(project.root)
    assert main(["scan", "app.py"]) == EXIT_USAGE
