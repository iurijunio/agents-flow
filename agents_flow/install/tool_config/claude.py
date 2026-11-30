"""Claude Code: permission rules, sandbox and hook entries in `.claude/settings.json`.

D2 rules render as `Bash(...)`, `PowerShell(...)` and `Edit(...)` in `permissions.ask|deny`.
Secrets render as `Read(./<glob>)` deny; an exception is a later `Read(!/<glob>)` deny, the
negation Claude applies to earlier rules of the same file (an `allow` cannot beat a `deny`).
The negation uses the project-root form: in the real run `Read(!./<glob>)` carved nothing out.
Safe commands go to `allow`. Each event the adapter supports runs the vendored entry script from
`$CLAUDE_PROJECT_DIR`. Every pattern, hook group and owned key is an owned entry of the merge, so
an update removes what the kit no longer writes and a different project value is a conflict.
"""

from pathlib import Path, PurePosixPath

from agents_flow.hooks.adapters.claude import SUPPORTED
from agents_flow.hooks.adapters.command_hooks import EVENT_NAMES
from agents_flow.install.merge.json_merge import JsonMerge, merge_json
from agents_flow.install.merge.result import OwnedEntry
from agents_flow.install.tool_config.json_files import command_group, hook_entries, key_entries, list_entries
from agents_flow.install.tool_config.request import ConfigRequest, ToolOutput, rendered
from agents_flow.install.vendor import ENTRY_SCRIPT
from agents_flow.install.writer import read_project_text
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


def hook_command(python: str) -> str:
    """Hook command: the entry script under the project dir that Claude Code exports."""
    return f'{python} "$CLAUDE_PROJECT_DIR/{ENTRY_SCRIPT}" claude'


def kit_entries(permissions: PermissionSet, python: str) -> tuple[OwnedEntry, ...]:
    """Every entry the kit owns in the settings file, in write order.

    `[sandbox]` has one mode, `workspace`: Claude's sandbox, which writes only in the project. With
    no allowed domains it has no network, so `network` adds no key: the user approves each domain.
    On native Windows the sandbox does not run.
    """
    patterns = [
        entry
        for effect, items in permission_lists(permissions).items()
        for entry in list_entries(["permissions", effect], items)
    ]
    return (
        *patterns,
        *key_entries(["permissions"], DEFAULT_MODE),
        *key_entries(["sandbox"], SANDBOX),
        *hook_entries(EVENTS, command_group(hook_command(python))),
    )


def merge(request: ConfigRequest) -> ToolOutput:
    """The settings file merge. Raise MergeError on a file that cannot be merged."""
    merge_request = JsonMerge(
        path=str(SETTINGS),
        before=read_project_text(request.target, SETTINGS),
        entries=request.kit(kit_entries(request.permissions, request.python)),
        prior=request.prior(SETTINGS),
    )
    return ToolOutput(merges=(merge_json(merge_request),))


def files(target: Path, permissions: PermissionSet, python: str) -> list[RenderedFile]:
    """The merged settings file for a dev install (no manifest: a first install every time)."""
    return rendered(merge(ConfigRequest(target, permissions, python)))
