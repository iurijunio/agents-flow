"""Check one file's text with every rule that applies to it and is not turned off."""

import ast
from collections.abc import Callable
from pathlib import PurePosixPath

from agents_flow.config.model import QualityConfig
from agents_flow.formats.quality_rules import (
    ENGLISH,
    FILE_LINES,
    FUNCTION_LINES,
    IMPORT_ALIAS,
    PARAMS,
    PRIVATE_USE,
    SWALLOWED_EXCEPT,
    SYNTAX,
)
from agents_flow.hooks.quality.model import Finding
from agents_flow.hooks.quality.rules import (
    english,
    file_lines,
    function_lines,
    import_alias,
    params,
    private_use,
    swallowed_except,
)
from agents_flow.hooks.quality.rules.context import RuleInput

PYTHON_SUFFIX = ".py"
PYTHON_RULES: dict[str, Callable[[RuleInput], list[Finding]]] = {
    FUNCTION_LINES: function_lines.check,
    PARAMS: params.check,
    SWALLOWED_EXCEPT: swallowed_except.check,
    PRIVATE_USE: private_use.check,
    IMPORT_ALIAS: import_alias.check,
    ENGLISH: english.check,
}


def active_rules(limits: QualityConfig) -> list[str]:
    """Python rule ids that run: not turned off, and `english` only when it is on."""
    return [rule for rule in PYTHON_RULES if rule not in limits.off and (rule != ENGLISH or limits.english)]


def parsed(path: str, text: str) -> ast.Module | Finding:
    """The syntax tree, or a `syntax` finding at the line that does not parse."""
    try:
        return ast.parse(text, filename=path)
    except (SyntaxError, ValueError) as error:
        line = getattr(error, "lineno", None) or 1
        return Finding(path, line, SYNTAX, 0, 0)


def python_findings(path: str, text: str, limits: QualityConfig) -> list[Finding]:
    """Findings of the Python rules; one `syntax` finding alone when the file does not parse."""
    tree = parsed(path, text)
    if isinstance(tree, Finding):
        return [tree]
    source = RuleInput(path, text, tree, limits)
    return [finding for rule in active_rules(limits) for finding in PYTHON_RULES[rule](source)]


def check_text(path: str, text: str, limits: QualityConfig) -> list[Finding]:
    """Every finding of one code file. Other languages get only the file line cap."""
    found = [] if FILE_LINES in limits.off else file_lines.check(path, text, limits)
    if PurePosixPath(path).suffix == PYTHON_SUFFIX:
        found.extend(python_findings(path, text, limits))
    return found
