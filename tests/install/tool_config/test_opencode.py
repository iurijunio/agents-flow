import json

import pytest

from agents_flow.install.tool_config.opencode import CONFIG, PLUGIN, files, merged_permissions, rule_entries
from tests.install.tool_config.rules_data import ASK_MIGRATION, ASK_PUSH, RULES

KIT_ASK = {"action": "shell", "resource": "git push *", "effect": "ask"}
PROJECT_DENY = {"action": "shell", "resource": "git push *", "effect": "deny"}
PROJECT_ALLOW = {"action": "read", "resource": "*", "effect": "allow"}


def test_rule_entries_cover_shell_and_edit():
    assert rule_entries(ASK_PUSH) == [KIT_ASK]
    assert rule_entries(ASK_MIGRATION) == [{"action": "edit", "resource": "migrations/*", "effect": "ask"}]


def test_project_denies_come_last_again():
    merged = merged_permissions([PROJECT_ALLOW, PROJECT_DENY], (ASK_PUSH,))
    assert merged == [PROJECT_ALLOW, PROJECT_DENY, KIT_ASK, PROJECT_DENY]


@pytest.mark.parametrize("project", [[PROJECT_ALLOW], [PROJECT_ALLOW, PROJECT_DENY], []])
def test_second_install_gives_the_same_list(project):
    first = merged_permissions(project, RULES)
    assert merged_permissions(first, RULES) == first
    assert merged_permissions(merged_permissions(first, RULES), RULES) == first


def test_files_keep_other_keys_and_fill_the_shim(tmp_path):
    (tmp_path / CONFIG).write_text(json.dumps({"theme": "dark"}), encoding="utf-8")
    config, plugin = files(tmp_path, RULES, "py -3")
    data = json.loads(config.content)
    assert data["theme"] == "dark"
    assert data["permissions"][0] == KIT_ASK
    assert plugin.path == PLUGIN
    assert 'const PYTHON: string[] = ["py", "-3"]' in plugin.content
    assert 'const ENTRY_SCRIPT = ".agents-flow/hooks/run.py"' in plugin.content
    assert "{{" not in plugin.content
