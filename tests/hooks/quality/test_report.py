from agents_flow.formats.quality_rules import FUNCTION_LINES, IMPORT_ALIAS, SWALLOWED_EXCEPT
from agents_flow.hooks.quality.model import Finding, QualityResult
from agents_flow.hooks.quality.report import MAX_LINES, OFF_HINT, format_report


def test_clean_result_gives_empty_text():
    assert format_report(QualityResult()) == ""


def test_lines_name_file_line_rule_and_limit():
    result = QualityResult(
        (
            Finding("src/a.py", 3, FUNCTION_LINES, 45, 40, "build"),
            Finding("src/a.py", 1, IMPORT_ALIAS, 0, 0, "shop"),
            Finding("src/a.py", 9, SWALLOWED_EXCEPT, 0, 0),
        )
    )
    lines = format_report(result).splitlines()
    assert lines[1:] == [
        "src/a.py:3 function-lines (45 > 40) build",
        "src/a.py:1 import-alias shop",
        "src/a.py:9 swallowed-except",
        OFF_HINT,
    ]


def test_report_caps_at_twenty_lines_and_shows_the_total():
    findings = tuple(Finding("a.py", line, SWALLOWED_EXCEPT, 0, 0) for line in range(1, 36))
    lines = format_report(QualityResult(findings)).splitlines()
    assert sum(1 for line in lines if line.startswith("a.py:")) == MAX_LINES
    assert "15 more, 35 in total" in lines[-2]
    assert lines[-1] == OFF_HINT
