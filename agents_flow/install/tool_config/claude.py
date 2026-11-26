"""Claude Code: permission rules and hook entries in `.claude/settings.json`.

Rules render as `Bash(...)`, `PowerShell(...)` and `Edit(...)` in `permissions.ask|deny`.
Each event the adapter supports runs the vendored entry script from `$CLAUDE_PROJECT_DIR`.
"""

from pathlib import Path, PurePosixPath

from agents_flow.hooks.adapters.claude import SUPPORTED
from agents_flow.hooks.adapters.command_hooks import EVENT_NAMES
from agents_flow.install.tool_config.json_files import (
    added,
    command_group,
    json_file,
    list_field,
    merged_hooks,
    object_field,
    read_object,
)
from agents_flow.install.vendor import ENTRY_SCRIPT
from agents_flow.permissions.rules import PermissionRule
from agents_flow.render.rendered import RenderedFile

SETTINGS = PurePosixPath(".claude/settings.json")
SHELL_TOOLS = ("Bash", "PowerShell")
EVENTS = tuple(EVENT_NAMES[kind] for kind in SUPPORTED)


def rule_patterns(rule: PermissionRule) -> list[str]:
    """Claude permission patterns of one rule."""
    globs = [f"{command} *" for command in rule.commands] + list(rule.shell_globs)
    shell = [f"{tool}({glob})" for glob in globs for tool in SHELL_TOOLS]
    return shell + [f"Edit({path})" for path in rule.claude_paths]


def permission_lists(rules: tuple[PermissionRule, ...]) -> dict[str, list[str]]:
    """Patterns by effect (`ask`, `deny`), in file order."""
    lists: dict[str, list[str]] = {}
    for rule in rules:
        lists.setdefault(str(rule.effect), []).extend(rule_patterns(rule))
    return lists


def hook_command(python: str) -> str:
    """Hook command: the entry script under the project dir that Claude Code exports."""
    return f'{python} "$CLAUDE_PROJECT_DIR/{ENTRY_SCRIPT}" claude'


def files(target: Path, rules: tuple[PermissionRule, ...], python: str) -> list[RenderedFile]:
    """The merged settings file."""
    settings = read_object(target, SETTINGS)
    permissions = dict(object_field(settings, "permissions", SETTINGS))
    for effect, patterns in permission_lists(rules).items():
        permissions[effect] = added(list_field(permissions, effect, SETTINGS), patterns)
    hooks = merged_hooks(
        object_field(settings, "hooks", SETTINGS),
        EVENTS,
        command_group(hook_command(python)),
        str(ENTRY_SCRIPT),
    )
    return [json_file(SETTINGS, {**settings, "permissions": permissions, "hooks": hooks})]
