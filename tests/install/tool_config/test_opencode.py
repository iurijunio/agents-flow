import json

import pytest

from agents_flow.install.merge.json_merge import manual_missing
from agents_flow.install.merge.prior import PriorState
from agents_flow.install.merge.result import OwnedEntry
from agents_flow.install.tool_config.opencode import (
    CONFIG,
    CONFIG_JSONC,
    PLUGIN,
    arrange,
    config_merge,
    files,
    rule_entries,
)
from agents_flow.install.tool_config.request import ConfigRequest
from agents_flow.permissions.rules import PermissionSet
from tests.install.tool_config.rules_data import ASK_MIGRATION, ASK_PUSH, PERMISSIONS, SANDBOX

KIT_ASK = {"action": "shell", "resource": "git push *", "effect": "ask"}
PROJECT_DENY = {"action": "shell", "resource": "git push *", "effect": "deny"}
PROJECT_ALLOW = {"action": "read", "resource": "*", "effect": "allow"}
OUTSIDE = {"action": "external_directory", "resource": "*", "effect": "ask"}
PUSH_ONLY = PermissionSet((ASK_PUSH,), SANDBOX)


def merged_permissions(existing: list, permissions: PermissionSet) -> list:
    document = {"permissions": list(existing)}
    arrange(permissions, document)
    return document["permissions"]


def read_rule(resource: str, effect: str) -> dict:
    return {"action": "read", "resource": resource, "effect": effect}


def test_rule_entries_cover_shell_and_edit():
    assert rule_entries(ASK_PUSH) == [KIT_ASK]
    assert rule_entries(ASK_MIGRATION) == [{"action": "edit", "resource": "migrations/*", "effect": "ask"}]


def test_project_denies_come_last_again():
    merged = merged_permissions([PROJECT_ALLOW, PROJECT_DENY], PUSH_ONLY)
    assert merged == [PROJECT_ALLOW, PROJECT_DENY, OUTSIDE, KIT_ASK, PROJECT_DENY]


def test_kit_block_runs_from_broad_to_strict():
    merged = merged_permissions([], PERMISSIONS)
    assert merged[:2] == [OUTSIDE, {"action": "shell", "resource": "git status *", "effect": "allow"}]
    reads = [entry for entry in merged if entry["action"] == "read"]
    assert reads[:2] == [read_rule(".env", "deny"), read_rule("*/.env", "deny")]
    assert read_rule("*.pem", "deny") in reads
    assert reads[-2:] == [read_rule(".env.example", "allow"), read_rule("*/.env.example", "allow")]
    assert merged.index(reads[-1]) < merged.index(KIT_ASK)


@pytest.mark.parametrize("project", [[PROJECT_ALLOW], [PROJECT_ALLOW, PROJECT_DENY], []])
def test_second_install_gives_the_same_list(project):
    first = merged_permissions(project, PERMISSIONS)
    assert merged_permissions(first, PERMISSIONS) == first
    assert merged_permissions(merged_permissions(first, PERMISSIONS), PERMISSIONS) == first


def test_files_keep_other_keys_and_fill_the_shim(tmp_path):
    (tmp_path / CONFIG).write_text(json.dumps({"theme": "dark"}), encoding="utf-8", newline="")
    config, plugin = files(tmp_path, PERMISSIONS, "py -3")
    data = json.loads(config.content)
    assert data["theme"] == "dark"
    assert data["permissions"][0] == OUTSIDE
    assert plugin.path == PLUGIN
    assert 'const PYTHON: string[] = ["py", "-3"]' in plugin.content
    assert 'const ENTRY_SCRIPT = ".agents-flow/runtime/run.py"' in plugin.content
    assert "{{" not in plugin.content


def test_jsonc_config_is_left_alone_with_a_snippet(tmp_path):
    before = '{\n  // mine\n  "theme": "dark"\n}\n'
    (tmp_path / CONFIG_JSONC).write_text(before, encoding="utf-8", newline="")
    result = config_merge(ConfigRequest(tmp_path, PUSH_ONLY, "python"))
    assert result.path == str(CONFIG_JSONC)
    assert result.kind == "manual"
    assert result.after == before
    assert json.loads(result.snippet) == {"permissions": [OUTSIDE, KIT_ASK]}
    assert manual_missing(before, result.entries) == result.entries


def test_update_and_uninstall_keep_the_project_rules(tmp_path):
    project = {"permissions": [PROJECT_ALLOW, PROJECT_DENY]}
    (tmp_path / CONFIG).write_text(json.dumps(project, indent=2) + "\n", encoding="utf-8", newline="")
    first = config_merge(ConfigRequest(tmp_path, PUSH_ONLY, "python"))
    assert first.entries[-1] == OwnedEntry("/permissions", PROJECT_DENY, in_array=True)
    (tmp_path / CONFIG).write_text(first.after, encoding="utf-8", newline="")
    priors = {str(CONFIG): PriorState(first.entries)}
    again = config_merge(ConfigRequest(tmp_path, PUSH_ONLY, "python", priors))
    assert again.after == first.after
    removed = config_merge(ConfigRequest(tmp_path, PUSH_ONLY, "python", priors, uninstall=True))
    assert json.loads(removed.after) == project
