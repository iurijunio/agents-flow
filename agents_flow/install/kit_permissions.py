"""The permission set one install renders: the kit rules, the project's choices, the safe commands.

It joins `permissions/project.py` with the renderer's skill folders and the kit's skill scripts,
which the `permissions` package must not import.
"""

from dataclasses import dataclass
from pathlib import Path

from agents_flow.config.model import Config
from agents_flow.definitions.skill_loader import load_skills
from agents_flow.permissions.project import Launchers, project_permissions, skill_scripts
from agents_flow.permissions.rules import KIT_RULES, PermissionSet, read_permissions
from agents_flow.render.targets import skill_folders


@dataclass(frozen=True)
class KitPermissions:
    """What the permission set depends on."""

    kit: Path
    config: Config
    tools: tuple[str, ...]
    python: str


def kit_permissions(request: KitPermissions) -> PermissionSet:
    """The rendered permission set. Raise RulesError, DefinitionError or ConfigError (no line)."""
    scripts = skill_scripts(load_skills(request.kit))
    launch = Launchers(skill_folders(request.tools), request.python, scripts)
    return project_permissions(read_permissions(request.kit / KIT_RULES), request.config, launch)
