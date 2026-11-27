"""Load every path-scoped rule of a kit: `rules/<name>.md` (format: `formats/path_rule.py`)."""

from pathlib import Path

from agents_flow.definitions.loader import read_unchanged
from agents_flow.formats.definition_error import DefinitionError
from agents_flow.formats.path_rule import PathRule, parse_path_rule

RULES_FOLDER = "rules"


def load_path_rule(path: Path) -> PathRule:
    """Load one rule file, keeping its text unchanged. Raise DefinitionError with every issue."""
    return parse_path_rule(read_unchanged(path), path.stem, path)


def load_path_rules(kit_dir: Path) -> tuple[PathRule, ...]:
    """Load all `rules/*.md` files of a kit; none when `rules/` is absent. Raise one DefinitionError."""
    rules_dir = kit_dir / RULES_FOLDER
    if not rules_dir.is_dir():
        return ()
    rules, issues = [], []
    for path in sorted(rules_dir.glob("*.md")):
        try:
            rules.append(load_path_rule(path))
        except DefinitionError as error:
            issues.extend(error.issues)
    if issues:
        raise DefinitionError(issues)
    return tuple(rules)
