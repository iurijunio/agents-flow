from pathlib import Path

import pytest

from agents_flow.config.model import Config, ConfigError, PermissionChoices
from agents_flow.config.test_patterns import to_pattern
from agents_flow.definitions.model import SkillDefinition
from agents_flow.permissions.project import (
    Launchers,
    SkillScripts,
    check_off,
    launcher_commands,
    project_permissions,
    skill_scripts,
)
from agents_flow.permissions.rules import read_permissions
from agents_flow.render.targets import skill_folders
from tests.hooks.conftest import RULES_FIXTURE

KIT = read_permissions(RULES_FIXTURE)
SKILLS = (SkillScripts("autonomous", ("work",)), SkillScripts("discovery", ("repo_map",)))


def test_safe_commands_for_claude_use_the_install_python():
    permissions = project_permissions(KIT, Config(), Launchers(skill_folders(["claude"]), "python3", SKILLS))
    assert permissions.safe_commands == (
        "git status",
        "git diff",
        "python3 .claude/skills/autonomous/scripts/work.py",
        "python3 .claude/skills/discovery/scripts/repo_map.py",
    )
    assert not any(".agents/" in command for command in permissions.safe_commands)


def test_codex_and_opencode_share_one_launcher_folder():
    commands = launcher_commands(Launchers(skill_folders(["claude", "codex", "opencode"]), "py", SKILLS[:1]))
    assert commands == (
        "py .claude/skills/autonomous/scripts/work.py",
        "py .agents/skills/autonomous/scripts/work.py",
    )


def test_approved_commands_follow_the_launchers():
    config = Config(test_patterns=(to_pattern("make test"),), lint_commands={"py": "ruff check {path}"})
    permissions = project_permissions(KIT, config, Launchers(skill_folders(["codex"]), "python", ()))
    assert permissions.safe_commands[2:] == ("make test", "ruff check")


def test_rule_off_is_not_in_the_set():
    config = Config(permissions=PermissionChoices(off=("delete",), secrets_add=("keys/**",)))
    permissions = project_permissions(KIT, config, Launchers(skill_folders(["claude"]), "python", ()))
    assert "delete" not in [rule.id for rule in permissions.rules]
    assert "keys/**" in permissions.secrets.paths


@pytest.mark.parametrize(
    ("off", "message"),
    [(("force-push",), "'force-push' cannot be turned off"), (("deploy",), "'deploy' is not a rule id")],
)
def test_locked_or_unknown_off_id_is_an_error(off, message):
    config = Config(permissions=PermissionChoices(off=off))
    with pytest.raises(ConfigError, match=message) as caught:
        check_off(KIT, config)
    assert caught.value.key == "permissions.off"


def skill(name: str, scripts: tuple[str, ...] = ()) -> SkillDefinition:
    return SkillDefinition(name, "Skill.", (), "Body.\n", (), Path(f"kit/skills/{name}/SKILL.md"), scripts)


def test_skill_scripts_keep_skills_with_scripts():
    skills = [skill("plain"), skill("tracker", ("work",))]
    assert skill_scripts(skills) == (SkillScripts("tracker", ("work",)),)
