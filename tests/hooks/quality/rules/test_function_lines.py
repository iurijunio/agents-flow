from agents_flow.config.model import QualityConfig
from agents_flow.formats.quality_rules import FUNCTION_LINES
from agents_flow.hooks.quality.model import Finding
from agents_flow.hooks.quality.rules.function_lines import check
from tests.hooks.quality.project_repo import function_text
from tests.hooks.quality.rules.rule_input import rule_input

LIMITS = QualityConfig(function_lines=4, test_function_lines=6)


def test_function_over_the_limit_is_reported_with_its_name():
    source = rule_input(function_text("ok", 4) + function_text("big", 5), limits=LIMITS)
    assert check(source) == [Finding("src/app.py", 5, FUNCTION_LINES, 5, 4, "big")]


def test_test_files_use_the_test_limit():
    text = function_text("test_long", 6) + function_text("test_longer", 7)
    found = check(rule_input(text, "tests/test_app.py", LIMITS))
    assert [(item.symbol, item.limit) for item in found] == [("test_longer", 6)]
