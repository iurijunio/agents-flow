from agents_flow.formats.quality_rules import FUNCTION_LINES, SWALLOWED_EXCEPT
from agents_flow.hooks.quality.model import Finding
from agents_flow.hooks.quality.no_worse import worse_findings


def long_function(line: int, size: int, name: str = "big") -> Finding:
    return Finding("a.py", line, FUNCTION_LINES, size, 40, name)


def swallow(line: int) -> Finding:
    return Finding("a.py", line, SWALLOWED_EXCEPT, 0, 0, "run")


def test_same_group_that_moved_lines_passes():
    assert worse_findings([long_function(30, 70)], [long_function(1, 70)]) == []


def test_smaller_measure_passes():
    assert worse_findings([long_function(1, 60)], [long_function(1, 70)]) == []


def test_larger_measure_blocks():
    assert worse_findings([long_function(1, 80)], [long_function(1, 70)]) == [long_function(1, 80)]


def test_new_symbol_blocks():
    found = worse_findings([long_function(1, 70), long_function(90, 45, "other")], [long_function(1, 70)])
    assert found == [long_function(90, 45, "other")]


def test_higher_count_in_a_group_blocks_the_group():
    assert worse_findings([swallow(3), swallow(9)], [swallow(3)]) == [swallow(3), swallow(9)]
