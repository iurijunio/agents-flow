"""`swallowed-except`: a bare `except:`, or a handler that does nothing, without `# swallow: <reason>`.

A handler does nothing when its body is only `pass`, `continue`, `break`, `return`, `return None`
or a constant expression. The symbol is the qualified name of the enclosing function.
"""

import ast

from agents_flow.formats.quality_rules import SWALLOWED_EXCEPT
from agents_flow.hooks.quality.model import Finding
from agents_flow.hooks.quality.rules.context import RuleInput, scoped_nodes

SWALLOW_MARK = "# swallow:"
QUIET_STATEMENTS = (ast.Pass, ast.Continue, ast.Break)


def is_quiet(statement: ast.stmt) -> bool:
    """True for a statement that neither logs nor raises."""
    if isinstance(statement, QUIET_STATEMENTS):
        return True
    if isinstance(statement, ast.Return):
        value = statement.value
        return value is None or (isinstance(value, ast.Constant) and value.value is None)
    return isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant)


def is_marked(handler: ast.ExceptHandler, lines: list[str]) -> bool:
    """True when the `except` line carries the swallow mark."""
    index = handler.lineno - 1
    return index < len(lines) and SWALLOW_MARK in lines[index]


def breaks_rule(handler: ast.ExceptHandler, lines: list[str]) -> bool:
    """True for a bare `except:` or a quiet handler, when its line has no swallow mark."""
    quiet = handler.type is None or all(is_quiet(statement) for statement in handler.body)
    return quiet and not is_marked(handler, lines)


def check(source: RuleInput) -> list[Finding]:
    """One finding per handler that breaks the rule, at its `except` line."""
    lines = source.lines
    return [
        Finding(source.path, node.lineno, SWALLOWED_EXCEPT, 0, 0, scope)
        for scope, node in scoped_nodes(source.tree)
        if isinstance(node, ast.ExceptHandler) and breaks_rule(node, lines)
    ]
