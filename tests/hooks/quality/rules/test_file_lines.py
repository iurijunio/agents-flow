from agents_flow.config.model import QualityConfig
from agents_flow.formats.quality_rules import FILE_LINES
from agents_flow.hooks.quality.model import Finding
from agents_flow.hooks.quality.rules.file_lines import check

LIMITS = QualityConfig(file_lines=3)


def test_file_at_the_limit_passes():
    assert check("a.go", "a\nb\nc\n", LIMITS) == []


def test_file_over_the_limit_is_reported_at_line_one():
    assert check("a.go", "a\nb\nc\nd\n", LIMITS) == [Finding("a.go", 1, FILE_LINES, 4, 3)]
