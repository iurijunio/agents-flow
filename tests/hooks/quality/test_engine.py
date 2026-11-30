"""Engine: the "Rules" and "Legacy code" scenarios of the stage 7 work file."""

from agents_flow.config.model import QualityConfig
from agents_flow.config.store import parse_config_text
from agents_flow.formats.quality_rules import ENGLISH, FILE_LINES, FUNCTION_LINES, PARAMS
from agents_flow.hooks.quality.engine import CheckRequest, Source, check_files
from tests.hooks.quality.project_repo import Project, function_text, git

LIMITS = QualityConfig()


def rules_of(project: Project, *paths: str, limits: QualityConfig = LIMITS) -> list[tuple[str, str, int]]:
    result = check_files(CheckRequest(project.root, limits, paths))
    return [(finding.path, finding.rule, finding.measure) for finding in result.findings]


def test_python_limits_report_file_line_rule_and_limit(project):
    project.write("src/app.py", function_text("long", 45) + function_text("wide", 3, params=6))
    result = check_files(CheckRequest(project.root, LIMITS, ("src/app.py",)))
    found = {(item.path, item.line, item.rule, item.measure, item.limit) for item in result.findings}
    assert found == {("src/app.py", 1, FUNCTION_LINES, 45, 40), ("src/app.py", 46, PARAMS, 6, 5)}


def test_other_language_gets_the_file_cap_only(project):
    project.write("web/app.ts", "let x = 1;\n" * 520)
    assert rules_of(project, "web/app.ts") == [("web/app.ts", FILE_LINES, 520)]


def test_skipped_paths_report_nothing(project):
    project.write("node_modules/lib/index.js", "x;\n" * 900)
    project.write("package-lock.json", "{}\n" * 900)
    assert rules_of(project, "node_modules/lib/index.js", "package-lock.json") == []


def test_git_ignored_and_kit_files_are_skipped(project):
    project.write(".gitignore", "gen/\n")
    project.write("gen/big.py", "x = 1\n" * 600)
    project.write("kit_hook.py", "x = 1\n" * 600)
    project.set_baseline("", kit_files=("kit_hook.py",))
    assert rules_of(project, "gen/big.py", "kit_hook.py") == []


def test_english_rule_runs_only_when_on(project):
    project.write("notes.py", "# comentário em português\nvalue = 1\n")
    assert rules_of(project, "notes.py") == []
    assert rules_of(project, "notes.py", limits=QualityConfig(english=True)) == [("notes.py", ENGLISH, 0)]


def test_config_limits_and_off_rules(project):
    config = parse_config_text('[quality]\nfile_lines = 300\noff = ["params"]\n')
    project.write("big.py", function_text("wide", 3, params=6) + "x = 1\n" * 317)
    assert rules_of(project, "big.py", limits=config.quality) == [("big.py", FILE_LINES, 320)]


def test_disabled_gate_reports_nothing(project):
    project.write("big.py", "x = 1\n" * 600)
    assert rules_of(project, "big.py", limits=QualityConfig(enabled=False)) == []


def test_new_file_after_the_baseline_gets_every_rule(project):
    project.write("old.py", "x = 1\n")
    project.set_baseline(project.commit("base"))
    project.write("new.py", function_text("short", 5))
    project.commit("add new")
    project.write("new.py", function_text("short", 5) + function_text("wide", 3, params=6))
    assert rules_of(project, "new.py") == [("new.py", PARAMS, 6)]


def legacy_project(project: Project) -> None:
    project.write("legacy.py", function_text("big", 70))
    project.set_baseline(project.commit("base"))


def test_legacy_file_not_made_worse_passes(project):
    legacy_project(project)
    project.write("legacy.py", function_text("helper", 10) + function_text("big", 70))
    assert rules_of(project, "legacy.py") == []


def test_legacy_file_made_worse_is_reported(project):
    legacy_project(project)
    project.write("legacy.py", function_text("big", 80))
    assert rules_of(project, "legacy.py") == [("legacy.py", FUNCTION_LINES, 80)]


def test_legacy_file_new_violation_is_reported(project):
    legacy_project(project)
    project.write("legacy.py", function_text("big", 70) + function_text("wide", 3, params=6))
    assert rules_of(project, "legacy.py") == [("legacy.py", PARAMS, 6)]


def test_no_baseline_checks_every_file(project):
    project.write("legacy.py", function_text("big", 70))
    assert rules_of(project, "legacy.py") == [("legacy.py", FUNCTION_LINES, 70)]


def test_staged_content_is_checked_not_the_worktree(project):
    project.write("a.py", "x = 1\n")
    project.commit("base")
    project.write("a.py", function_text("big", 50))
    git(project.root, "add", "a.py")
    project.write("a.py", "x = 1\n")
    result = check_files(CheckRequest(project.root, LIMITS, ("a.py",), Source.STAGED))
    assert [item.rule for item in result.findings] == [FUNCTION_LINES]


def test_deleted_file_has_nothing_to_check(project):
    assert rules_of(project, "gone.py") == []
