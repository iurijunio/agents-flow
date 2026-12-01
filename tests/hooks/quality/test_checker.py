from agents_flow.config.model import QualityConfig
from agents_flow.formats.quality_rules import FILE_LINES, IMPORT_ALIAS, PARAMS, PRIVATE_USE, RULE_IDS, SYNTAX
from agents_flow.hooks.quality.checker import active_rules, check_text
from tests.hooks.quality.project_repo import function_text

WIDE = function_text("wide", 3, params=6)


def rules(path: str, text: str, limits: QualityConfig) -> list[str]:
    return sorted(finding.rule for finding in check_text(path, text, limits))


def test_python_file_gets_python_rules():
    limits = QualityConfig(off=())
    assert rules("a.py", "import os as o\n" + WIDE, limits) == [IMPORT_ALIAS, PARAMS]


def test_style_rules_are_off_by_default():
    assert set(QualityConfig().off) == {PRIVATE_USE, IMPORT_ALIAS}


def test_unparsable_python_gets_file_lines_and_syntax_only():
    text = "def broken(:\n" * 4
    assert rules("a.py", text, QualityConfig(file_lines=3)) == [FILE_LINES, SYNTAX]


def test_syntax_finding_names_the_bad_line():
    found = check_text("a.py", "x = 1\ny = (\n", QualityConfig())
    assert [(item.rule, item.line) for item in found] == [(SYNTAX, 2)]


def test_off_rules_do_not_run_even_file_lines():
    limits = QualityConfig(file_lines=1, off=(FILE_LINES, PARAMS))
    assert rules("a.py", WIDE, limits) == []


def test_other_languages_get_the_file_cap_only():
    text = "function f(a, b, c, d, e, f, g) {}\n" * 3
    assert rules("a.js", text, QualityConfig(file_lines=2)) == [FILE_LINES]


def test_every_rule_can_run_and_english_needs_its_switch():
    assert set(active_rules(QualityConfig(english=True, off=()))) == set(RULE_IDS) - {FILE_LINES}
    assert "english" not in active_rules(QualityConfig())
