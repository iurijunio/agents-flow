"""Load and validate every path-scoped rule of a kit: `rules/<name>.md`."""

from pathlib import Path

from agents_flow.definitions.frontmatter import parse_document
from agents_flow.definitions.loader import read_unchanged
from agents_flow.definitions.model import DefinitionError, PathRule
from agents_flow.definitions.path_rule_fields import validate_rule

RULES_FOLDER = "rules"
BOM = "﻿"


def parse_path_rule(text: str, stem: str, source: Path) -> PathRule:
    """Parse and check the text of one rule file. Raise DefinitionError listing every issue."""
    try:
        raw = parse_document(text.removeprefix(BOM))
    except ValueError as error:
        raise DefinitionError([f"{source}: {error}"]) from error
    issues = validate_rule(raw.fields, raw.body, stem)
    if issues:
        raise DefinitionError([f"{source}: {issue}" for issue in issues])
    return PathRule(
        name=raw.fields["name"],
        paths=tuple(raw.fields["paths"]),
        body=raw.body.strip() + "\n",
        text=text,
        source=source,
    )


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
