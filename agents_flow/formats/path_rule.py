"""Parse one path-scoped rule file (`rules/<name>.md`): TOML frontmatter, then the rule body.

The renderer reads the kit's rules with it and the path rules hook reads the vendored copies.
"""

from dataclasses import dataclass
from pathlib import Path

from agents_flow.formats.basic_strings import BOM
from agents_flow.formats.definition_error import DefinitionError
from agents_flow.formats.frontmatter import parse_document
from agents_flow.formats.path_rule_fields import validate_rule


@dataclass(frozen=True)
class PathRule:
    """One path-scoped rule: `kit/rules/<name>.md`. `text` is the source file, unchanged."""

    name: str
    paths: tuple[str, ...]
    body: str
    text: str
    source: Path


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
