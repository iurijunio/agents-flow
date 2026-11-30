"""Build a `RuleInput` from Python text for the rule tests."""

import ast
import textwrap

from agents_flow.config.model import QualityConfig
from agents_flow.hooks.quality.rules.context import RuleInput


def rule_input(text: str, path: str = "src/app.py", limits: QualityConfig | None = None) -> RuleInput:
    """Dedented text parsed as one file at `path`."""
    clean = textwrap.dedent(text)
    return RuleInput(path, clean, ast.parse(clean), limits or QualityConfig())
