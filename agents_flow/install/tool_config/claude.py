"""Claude Code: permission rules, sandbox and hook entries in `.claude/settings.json`.

D2 rules render as `Bash(...)`, `PowerShell(...)` and `Edit(...)` in `permissions.ask|deny`.
Secrets render as `Read(./<glob>)` deny; an exception is a later `Read(!/<glob>)` deny, the
negation Claude applies to earlier rules of the same file (an `allow` cannot beat a `deny`).
The negation uses the project-root form: in the real run `Read(!./<glob>)` carved nothing out.
Safe commands go to `allow`. Each event the adapter supports runs the vendored entry script from
`$CLAUDE_PROJECT_DIR`.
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
    with_owned,
)
from agents_flow.install.vendor import ENTRY_SCRIPT
from agents_flow.permissions.globs import expand_braces, prefix_glob
from agents_flow.permissions.rules import PermissionRule, PermissionSet
from agents_flow.permissions.tables import Secrets
from agents_flow.render.rendered import RenderedFile

SETTINGS = PurePosixPath(".claude/settings.json")
SHELL_TOOLS = ("Bash", "PowerShell")
EVENTS = tuple(EVENT_NAMES[kind] for kind in SUPPORTED)
DEFAULT_MODE = {"defaultMode": "acceptEdits"}
SANDBOX = {"enabled": True, "autoAllowBashIfSandboxed": True}


def shell_patterns(globs: list[str]) -> list[str]:
    """`Bash(...)` and `PowerShell(...)` for each whole-command glob."""
    return [f"{tool}({glob})" for glob in globs for tool in SHELL_TOOLS]


def rule_patterns(rule: PermissionRule) -> list[str]:
    """Claude permission patterns of one rule."""
    shell = shell_patterns([prefix_glob(command) for command in rule.commands] + list(rule.shell_globs))
    return shell + [f"Edit({path})" for path in rule.claude_paths]


def secret_patterns(secrets: Secrets) -> list[str]:
    """`Read` denies for the secret globs, then the negated exceptions."""
    paths = [glob for path in secrets.paths for glob in expand_braces(path)]
    exceptions = [glob for path in secrets.exceptions for glob in expand_braces(path)]
    return [f"Read(./{glob})" for glob in paths] + [f"Read(!/{glob})" for glob in exceptions]


def permission_lists(permissions: PermissionSet) -> dict[str, list[str]]:
    """Patterns by effect (`allow`, `ask`, `deny`), in file order; secrets close the deny list."""
    lists: dict[str, list[str]] = {}
    if permissions.safe_commands:
        lists["allow"] = shell_patterns([prefix_glob(command) for command in permissions.safe_commands])
    for rule in permissions.rules:
        lists.setdefault(str(rule.effect), []).extend(rule_patterns(rule))
    secrets = secret_patterns(permissions.secrets)
    if secrets:
        lists["deny"] = [*lists.get("deny", []), *secrets]
    return lists


def sandbox_settings(existing: dict) -> dict:
    """The `sandbox` object: the project's keys plus the kit's (a different project value is an error).

    `[sandbox]` has one mode, `workspace`: Claude's sandbox, which writes only in the project. With no
    allowed domains it has no network, so `network` adds no key: the user approves each domain.
    On native Windows the sandbox does not run.
    """
    return with_owned(existing, SANDBOX, "sandbox")


def hook_command(python: str) -> str:
    """Hook command: the entry script under the project dir that Claude Code exports."""
    return f'{python} "$CLAUDE_PROJECT_DIR/{ENTRY_SCRIPT}" claude'


def merged_permissions(existing: dict, permissions: PermissionSet) -> dict:
    """The `permissions` object: the project's lists plus the kit patterns, and the default mode."""
    result = dict(existing)
    for effect, patterns in permission_lists(permissions).items():
        result[effect] = added(list_field(result, effect, SETTINGS), patterns)
    return with_owned(result, DEFAULT_MODE, "permissions")


def files(target: Path, permissions: PermissionSet, python: str) -> list[RenderedFile]:
    """The merged settings file."""
    settings = read_object(target, SETTINGS)
    hooks = merged_hooks(
        object_field(settings, "hooks", SETTINGS),
        EVENTS,
        command_group(hook_command(python)),
        str(ENTRY_SCRIPT),
    )
    merged = {
        **settings,
        "permissions": merged_permissions(object_field(settings, "permissions", SETTINGS), permissions),
        "sandbox": sandbox_settings(object_field(settings, "sandbox", SETTINGS)),
        "hooks": hooks,
    }
    return [json_file(SETTINGS, merged)]
