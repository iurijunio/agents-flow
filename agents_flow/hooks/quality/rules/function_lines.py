"""`function-lines`: a function longer than `function_lines` (`test_function_lines` in a test file)."""

from agents_flow.formats.quality_rules import FUNCTION_LINES
from agents_flow.hooks.quality.model import Finding
from agents_flow.hooks.quality.rules.context import RuleInput, qualified_functions


def check(source: RuleInput) -> list[Finding]:
    """One finding per function over the limit, at its `def` line."""
    limit = source.limits.test_function_lines if source.is_test else source.limits.function_lines
    found = []
    for name, node in qualified_functions(source.tree):
        size = (node.end_lineno or node.lineno) - node.lineno + 1
        if size > limit:
            found.append(Finding(source.path, node.lineno, FUNCTION_LINES, size, limit, name))
    return found
