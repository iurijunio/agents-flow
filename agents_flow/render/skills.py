"""Render a skill as an Agent Skills folder: `<skills folder>/<name>/SKILL.md` plus its files.

The frontmatter holds only `name` and `description`; the notice is an HTML comment after it.
"""

from pathlib import PurePosixPath

from agents_flow.definitions.model import SkillDefinition
from agents_flow.definitions.skill_loader import SKILL_FILE, SKILLS_FOLDER
from agents_flow.render.rendered import RenderedFile, notice
from agents_flow.render.serialize import html_comment, markdown_document, yaml_frontmatter


def skill_document(skill: SkillDefinition) -> str:
    """Frontmatter, the generated notice, then the body."""
    frontmatter = yaml_frontmatter(None, {"name": skill.name, "description": skill.description})
    comment = html_comment(notice(f"{SKILLS_FOLDER}/{skill.name}/{SKILL_FILE}"))
    return markdown_document(frontmatter, f"{comment}\n\n{skill.body}")


def render(skill: SkillDefinition, skills_folder: PurePosixPath) -> list[RenderedFile]:
    """The rendered `SKILL.md` and every other skill file, under `skills_folder/<name>/`."""
    folder = skills_folder / skill.name
    copies = [RenderedFile(folder / file.path, file.content) for file in skill.files]
    return [RenderedFile(folder / SKILL_FILE, skill_document(skill)), *copies]
