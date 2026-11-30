"""`params`: a function with more than `params` parameters, without `self` and `cls`.

Test files are exempt: pytest fixtures arrive as parameters.
"""

import ast

from agents_flow.formats.quality_rules import PARAMS
from agents_flow.hooks.quality.model import Finding
from agents_flow.hooks.quality.rules.context import RuleInput, qualified_functions

RECEIVERS = frozenset({"self", "cls"})


def count_params(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """Named parameters of the function, without `self` and `cls` (`*args` and `**kwargs` excluded)."""
    named = (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs)
    return sum(1 for arg in named if arg.arg not in RECEIVERS)


def check(source: RuleInput) -> list[Finding]:
    """One finding per function over the limit, at its `def` line."""
    if source.is_test:
        return []
    limit = source.limits.params
    found = []
    for name, node in qualified_functions(source.tree):
        count = count_params(node)
        if count > limit:
            found.append(Finding(source.path, node.lineno, PARAMS, count, limit, name))
    return found
