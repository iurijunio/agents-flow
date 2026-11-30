"""The permission set an install renders for one project: kit rules plus the project's choices.

Contract: "Permission rules format" (project changes, safe commands) in docs/design.md. The safe
commands are the kit's git read-only prefixes, the skill script launchers of the installed tools
run with the install's Python command, and the test and lint commands the user approved.
"""

from collections.abc import Iterable
from dataclasses import dataclass, replace
from pathlib import PurePosixPath

from agents_flow.config.model import Config
from agents_flow.config.permission_choices import off_error
from agents_flow.definitions.model import SkillDefinition
from agents_flow.definitions.script_commands import SCRIPTS_FOLDER
from agents_flow.permissions.approved_commands import approved_commands
from agents_flow.permissions.choices import apply_choices, joined
from agents_flow.permissions.rules import PermissionSet, rule_ids

LOCKED_RULES = frozenset({"force-push"})


@dataclass(frozen=True)
class SkillScripts:
    """The script names of one skill."""

    skill: str
    scripts: tuple[str, ...]


@dataclass(frozen=True)
class Launchers:
    """What the skill launcher commands need: the skills folders of the installed tools
    (`agents_flow.render.targets.skill_folders`), the Python command and the skill scripts."""

    skill_folders: tuple[PurePosixPath, ...]
    python: str
    skills: tuple[SkillScripts, ...] = ()


def skill_scripts(skills: Iterable[SkillDefinition]) -> tuple[SkillScripts, ...]:
    """The skills that have scripts, with their script names."""
    return tuple(SkillScripts(skill.name, skill.scripts) for skill in skills if skill.scripts)


def launcher_commands(launch: Launchers) -> tuple[str, ...]:
    """`<python> <skills folder>/<skill>/scripts/<script>.py` per skill script, once per skills folder."""
    return tuple(
        f"{launch.python} {folder / item.skill / SCRIPTS_FOLDER / script}.py"
        for folder in launch.skill_folders
        for item in launch.skills
        for script in item.scripts
    )


def check_off(permissions: PermissionSet, config: Config) -> None:
    """Raise ConfigError (key `permissions.off`) for a locked rule or an id the rules do not have."""
    known = rule_ids(permissions)
    for rule_id in config.permissions.off:
        if rule_id in LOCKED_RULES:
            raise off_error(rule_id, "cannot be turned off")
        if rule_id not in known:
            raise off_error(rule_id, "is not a rule id")


def project_permissions(permissions: PermissionSet, config: Config, launch: Launchers) -> PermissionSet:
    """The kit set with the project's choices applied and the generated safe commands.

    Raise ConfigError for a bad `off` id; `agents_flow.config.store.locate_error` adds its line.
    """
    check_off(permissions, config)
    chosen = apply_choices(permissions, config.permissions)
    generated = joined(launcher_commands(launch), approved_commands(config))
    return replace(chosen, safe_commands=joined(permissions.safe_commands, generated))
