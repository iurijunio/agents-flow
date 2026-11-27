"""Render a skill as an Agent Skills folder: `<skills folder>/<name>/SKILL.md`, launchers and files.

The frontmatter holds `name`, `description` and, in Claude, `allowed-tools` for the skill's
launchers. The notice is an HTML comment after it. The `{skill_dir}` marker becomes
`${CLAUDE_SKILL_DIR}` in Claude and the project path of the skill elsewhere. The `status` command
is a `!` injection in Claude and a "Run first" step elsewhere.
"""

from dataclasses import dataclass
from pathlib import PurePosixPath

from agents_flow.definitions.model import SkillDefinition
from agents_flow.definitions.script_commands import SKILL_DIR_MARKER, script_command
from agents_flow.definitions.skill_loader import SKILL_FILE, SKILLS_FOLDER
from agents_flow.render.rendered import RenderedFile, notice
from agents_flow.render.serialize import YamlValue, html_comment, markdown_document, yaml_frontmatter
from agents_flow.render.skill_launcher import launchers

CLAUDE_SKILL_DIR = "${CLAUDE_SKILL_DIR}"
SHELL_TOOLS = ("Bash", "PowerShell")


@dataclass(frozen=True)
class SkillLayout:
    """Where a tool reads skills, and whether it has Claude's native script support."""

    folder: PurePosixPath
    native_scripts: bool


CLAUDE_LAYOUT = SkillLayout(PurePosixPath(".claude/skills"), native_scripts=True)
SHARED_LAYOUT = SkillLayout(PurePosixPath(".agents/skills"), native_scripts=False)


def skill_dir(skill: SkillDefinition, layout: SkillLayout) -> str:
    """Value of the `{skill_dir}` marker for this layout."""
    return CLAUDE_SKILL_DIR if layout.native_scripts else str(layout.folder / skill.name)


def allowed_tools(skill: SkillDefinition) -> list[str]:
    """Claude permission rules that let the skill run its launchers with any arguments."""
    commands = [script_command(name).replace(SKILL_DIR_MARKER, CLAUDE_SKILL_DIR) for name in skill.scripts]
    return [f"{tool}({command} *)" for command in commands for tool in SHELL_TOOLS]


def status_step(skill: SkillDefinition, layout: SkillLayout) -> str:
    """Line that puts the status output first: `!` injection in Claude, a step elsewhere."""
    if skill.status is None:
        return ""
    command = skill.status.replace(SKILL_DIR_MARKER, skill_dir(skill, layout))
    line = f"Current status: !`{command}`" if layout.native_scripts else f"Run first: `{command}`"
    return f"{line}\n\n"


def skill_document(skill: SkillDefinition, layout: SkillLayout) -> str:
    """Frontmatter, the generated notice, the status step, then the body."""
    fields: dict[str, YamlValue] = {"name": skill.name, "description": skill.description}
    if layout.native_scripts and skill.scripts:
        fields["allowed-tools"] = allowed_tools(skill)
    comment = html_comment(notice(f"{SKILLS_FOLDER}/{skill.name}/{SKILL_FILE}"))
    body = skill.body.replace(SKILL_DIR_MARKER, skill_dir(skill, layout))
    return markdown_document(
        yaml_frontmatter(None, fields), f"{comment}\n\n{status_step(skill, layout)}{body}"
    )


def render(skill: SkillDefinition, layout: SkillLayout) -> list[RenderedFile]:
    """The rendered `SKILL.md`, the script launchers and every other skill file."""
    folder = layout.folder / skill.name
    copies = [RenderedFile(folder / file.path, file.content) for file in skill.files]
    document = RenderedFile(folder / SKILL_FILE, skill_document(skill, layout))
    return [document, *launchers(skill, folder), *copies]
