"""OpenCode: permission rules in `opencode.json` `permissions`, the main agent, and the V2 plugin shim.

The kit's main agent is the default (`default_agent`) and the built-in agents are off
(`agents.<id>.disabled`), so a session starts on the kit flow. A different project value is a
conflict; the default keeps it.

OpenCode applies the last matching rule, so the list is: the project's own rules, the kit rules,
then the project's `deny` rules again; a project `deny` never drops to a kit `ask`. Kit rules
from an earlier install are removed first, so a second install gives the same file. The kit block
runs from broad to strict: `external_directory` ask, safe command `shell` allows, secret `read`
denies, their exceptions as `read` allows, then the D2 rules.
A project `opencode.jsonc` (or JSON with comments) is not rewritten: the merge is manual and the
plan prints the snippet. The shim (`templates/opencode_plugin.ts`) spawns the vendored runner;
it follows the JSON contract in `agents_flow/hooks/adapters/opencode.py`.
"""

import json
import shlex
from functools import partial
from importlib.resources import files as package_files
from pathlib import Path, PurePosixPath

from agents_flow.definitions.model import MAIN_AGENT_NAME
from agents_flow.install.merge.json_merge import JsonMerge, merge_json
from agents_flow.install.merge.pointer import remove
from agents_flow.install.merge.result import MergeError, MergeResult, OwnedEntry
from agents_flow.install.tool_config.json_files import key_entries, list_entries
from agents_flow.install.tool_config.request import ConfigRequest, ToolOutput, rendered
from agents_flow.install.vendor import ENTRY_SCRIPT
from agents_flow.install.writer import read_project_text, resolve_inside
from agents_flow.permissions.globs import opencode_globs, prefix_glob
from agents_flow.permissions.rules import Effect, PermissionRule, PermissionSet
from agents_flow.permissions.tables import Secrets
from agents_flow.render.rendered import RenderedFile

CONFIG = PurePosixPath("opencode.json")
CONFIG_JSONC = PurePosixPath("opencode.jsonc")
PLUGIN = PurePosixPath(".opencode/plugins/agents-flow/index.ts")
TEMPLATE = "opencode_plugin.ts"
PLACEHOLDERS = ("{{python}}", "{{entry_script}}")
BUILT_IN_AGENTS = ("build", "plan", "general", "explore")


def permission_entry(action: str, resource: str, effect: str) -> dict[str, str]:
    """One OpenCode permission rule."""
    return {"action": action, "resource": resource, "effect": effect}


def rule_entries(rule: PermissionRule) -> list[dict[str, str]]:
    """OpenCode `{action, resource, effect}` entries of one rule."""
    shell = [prefix_glob(command) for command in rule.commands] + list(rule.shell_globs)
    entries = [("shell", glob) for glob in shell] + [("edit", path) for path in rule.opencode_paths]
    return [permission_entry(action, resource, str(rule.effect)) for action, resource in entries]


def secret_entries(secrets: Secrets) -> list[dict[str, str]]:
    """`read` denies for the secret globs, then `read` allows for the exceptions."""
    denies = [
        permission_entry("read", glob, "deny") for path in secrets.paths for glob in opencode_globs(path)
    ]
    allows = [
        permission_entry("read", glob, "allow")
        for path in secrets.exceptions
        for glob in opencode_globs(path)
    ]
    return denies + allows


def kit_entries(permissions: PermissionSet) -> list[dict[str, str]]:
    """The kit block, from broad to strict."""
    safe = [permission_entry("shell", prefix_glob(command), "allow") for command in permissions.safe_commands]
    rules = [item for rule in permissions.rules for item in rule_entries(rule)]
    outside = permission_entry("external_directory", "*", "ask")
    return [outside, *safe, *secret_entries(permissions.secrets), *rules]


def project_denies(entries: list) -> list:
    """The `deny` entries of a list, in order."""
    return [entry for entry in entries if isinstance(entry, dict) and entry.get("effect") == Effect.DENY]


def project_entries(existing: list, kit: list) -> list:
    """The project's own rules: without the kit block of an earlier install and its deny copies."""
    for start in range(len(existing) - len(kit) + 1):
        if kit and existing[start : start + len(kit)] == kit:
            before, after = existing[:start], existing[start + len(kit) :]
            copies = project_denies(before)
            if after[: len(copies)] == copies:
                after = after[len(copies) :]
            return before + after
    return [entry for entry in existing if entry not in kit]


def plugin_text(python: str) -> str:
    """The shim with the Python command and the entry script filled in as JSON literals.

    The shim spawns Python without a shell, so the command is written as an argument list.
    """
    text = package_files("agents_flow.install.templates").joinpath(TEMPLATE).read_text(encoding="utf-8")
    values = (shlex.split(python), str(ENTRY_SCRIPT))
    for placeholder, value in zip(PLACEHOLDERS, values, strict=True):
        text = text.replace(placeholder, json.dumps(value))
    return text


def config_path(target: Path) -> PurePosixPath:
    """The project's `opencode.jsonc` when it has one, else `opencode.json`."""
    return CONFIG_JSONC if resolve_inside(target, CONFIG_JSONC).is_file() else CONFIG


def arrange(
    permissions: PermissionSet, document: dict, removed: tuple[str, ...] = ()
) -> tuple[OwnedEntry, ...]:
    """Delete the `removed` settings, then put project rules, kit rules, project denies again;
    return the kit rules and the copies as owned items."""
    for pointer in removed:
        remove(document, pointer)
    existing = document.get("permissions", [])
    if not isinstance(existing, list):
        raise MergeError("'/permissions' must be a list")
    kit = kit_entries(permissions)
    project = project_entries(existing, kit)
    copies = project_denies(project)
    document["permissions"] = [*project, *kit, *copies]
    return list_entries(["permissions"], [*kit, *copies])


def agent_entries() -> tuple[OwnedEntry, ...]:
    """The kit main agent as the default agent, and each built-in agent turned off."""
    disabled = tuple(
        entry for name in BUILT_IN_AGENTS for entry in key_entries(["agents", name], {"disabled": True})
    )
    return key_entries([], {"default_agent": MAIN_AGENT_NAME}) + disabled


def config_merge(request: ConfigRequest) -> MergeResult:
    """The config file merge. Raise MergeError on a file that cannot be merged."""
    path = config_path(request.target)
    return merge_json(
        JsonMerge(
            path=str(path),
            before=read_project_text(request.target, path),
            entries=request.kit(
                list_entries(["permissions"], kit_entries(request.permissions)) + agent_entries()
            ),
            prior=request.prior(path),
            arrange=partial(arrange, request.permissions, removed=request.remove),
        )
    )


def merge(request: ConfigRequest) -> ToolOutput:
    """The plugin shim (whole) and the config merge."""
    plugin = RenderedFile(PLUGIN, plugin_text(request.python))
    return ToolOutput(files=(plugin,), merges=(config_merge(request),))


def files(target: Path, permissions: PermissionSet, python: str) -> list[RenderedFile]:
    """The merged config file and the plugin shim for a dev install."""
    output = merge(ConfigRequest(target, permissions, python))
    return [*rendered(ToolOutput(merges=output.merges)), *output.files]
