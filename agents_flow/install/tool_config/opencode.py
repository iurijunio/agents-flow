"""OpenCode: permission rules in `opencode.json` `permissions`, and the V2 plugin shim.

OpenCode applies the last matching rule, so the list is: the project's own rules, the kit rules,
then the project's `deny` rules again; a project `deny` never drops to a kit `ask`. Kit rules
from an earlier install are removed first, so a second install gives the same file. The kit block
runs from broad to strict: `external_directory` ask, safe command `shell` allows, secret `read`
denies, their exceptions as `read` allows, then the D2 rules.
The shim (`templates/opencode_plugin.ts`) spawns the vendored runner; it follows the JSON
contract in `agents_flow/hooks/adapters/opencode.py`.
"""

import json
import shlex
from importlib.resources import files as package_files
from pathlib import Path, PurePosixPath

from agents_flow.install.tool_config.json_files import json_file, list_field, read_object
from agents_flow.install.vendor import ENTRY_SCRIPT
from agents_flow.permissions.globs import opencode_globs, prefix_glob
from agents_flow.permissions.rules import Effect, PermissionRule, PermissionSet
from agents_flow.permissions.tables import Secrets
from agents_flow.render.rendered import RenderedFile

CONFIG = PurePosixPath("opencode.json")
PLUGIN = PurePosixPath(".opencode/plugins/agents-flow/index.ts")
TEMPLATE = "opencode_plugin.ts"
PLACEHOLDERS = ("{{python}}", "{{entry_script}}")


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


def merged_permissions(existing: list, permissions: PermissionSet) -> list:
    """Project rules, kit rules, project denies again."""
    kit = kit_entries(permissions)
    project = project_entries(existing, kit)
    return [*project, *kit, *project_denies(project)]


def plugin_text(python: str) -> str:
    """The shim with the Python command and the entry script filled in as JSON literals.

    The shim spawns Python without a shell, so the command is written as an argument list.
    """
    text = package_files("agents_flow.install.templates").joinpath(TEMPLATE).read_text(encoding="utf-8")
    values = (shlex.split(python), str(ENTRY_SCRIPT))
    for placeholder, value in zip(PLACEHOLDERS, values, strict=True):
        text = text.replace(placeholder, json.dumps(value))
    return text


def files(target: Path, permissions: PermissionSet, python: str) -> list[RenderedFile]:
    """The merged config file and the plugin shim."""
    config = read_object(target, CONFIG)
    merged = merged_permissions(list_field(config, "permissions", CONFIG), permissions)
    return [
        json_file(CONFIG, {**config, "permissions": merged}),
        RenderedFile(PLUGIN, plugin_text(python)),
    ]
