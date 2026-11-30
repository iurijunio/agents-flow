from dataclasses import replace

from agents_flow.config.model import Config, QualityConfig
from agents_flow.hooks.quality.engine import Source
from agents_flow.hooks.quality.gate_entry import changed_code_paths, gate_report
from tests.hooks.quality.project_repo import function_text, git


def test_report_names_the_finding(project):
    project.write("app.py", function_text("long", 45))
    assert "app.py:1 function-lines (45 > 40) long" in gate_report(project.root, Config(), ["app.py"])


def test_gate_off_gives_an_empty_report(project):
    project.write("app.py", function_text("long", 45))
    config = replace(Config(), quality=QualityConfig(enabled=False))
    assert gate_report(project.root, config, ["app.py"]) == ""


def test_staged_source_reads_the_index(project):
    project.write("app.py", function_text("short", 5))
    git(project.root, "add", "app.py")
    project.write("app.py", function_text("long", 45))
    assert gate_report(project.root, Config(), ["app.py"], Source.STAGED) == ""


def test_contract_paths_are_skipped(project):
    project.write("api/schema.py", function_text("long", 45))
    config = replace(Config(), contract_paths=("api/",))
    assert gate_report(project.root, config, ["api/schema.py"]) == ""


def test_changed_code_paths_keep_code_files_in_order(project):
    project.write("b.py", "x = 1\n")
    project.write("a.ts", "let x = 1;\n")
    project.write("notes.md", "text\n")
    assert changed_code_paths(project.root) == ("a.ts", "b.py")
