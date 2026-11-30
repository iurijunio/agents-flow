"""Render a whole kit folder: agents, skills and path rules for the chosen tools."""

from pathlib import Path

from agents_flow.definitions.loader import load_kit
from agents_flow.definitions.path_rule_loader import load_path_rules
from agents_flow.definitions.skill_loader import load_skills
from agents_flow.formats.definition_error import DefinitionError
from agents_flow.render.rendered import RenderedFile
from agents_flow.render.targets import Tiers, render_all, render_rules, render_skills


def render_kit(kit: Path, tools: tuple[str, ...], tiers: Tiers | None = None) -> list[RenderedFile]:
    """Rendered agents (with the project tiers), skills and path rules.

    Raise one DefinitionError with every issue of the kit.
    """
    files: list[RenderedFile] = []
    issues: list[str] = []
    steps = (
        lambda: render_all(load_kit(kit), tools, tiers),
        lambda: render_skills(load_skills(kit), tools),
        lambda: render_rules(load_path_rules(kit), tools),
    )
    for step in steps:
        try:
            files += step()
        except DefinitionError as error:
            issues += error.issues
    if issues:
        raise DefinitionError(issues)
    return files
