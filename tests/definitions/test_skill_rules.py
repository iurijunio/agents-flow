from pathlib import Path

import pytest

from agents_flow.definitions.skill_rules import check_skill_name, validate_skill_fields


@pytest.mark.parametrize("name", ["clarify", "prd", "a1-b2", "x" * 64])
def test_valid_skill_names_pass(name: str):
    assert check_skill_name(name, name) == []


@pytest.mark.parametrize("name", ["", "-lead", "trail-", "dou--ble", "Upper", "under_score", "x" * 65, 7])
def test_invalid_skill_names_fail(name: object):
    assert check_skill_name(name, "folder")[0].startswith("name: must be 1-64 characters")


def test_skill_name_must_equal_folder():
    assert check_skill_name("clarify", "prd") == ["name: 'clarify' must equal the folder name 'prd'"]


def test_validate_reports_unknown_and_missing_keys(tmp_path: Path):
    fields = {"name": "prd", "description": "Write the PRD.", "tier": "fast"}
    assert validate_skill_fields(fields, "prd", tmp_path) == [
        "partials: required key is missing",
        "tier: unknown key",
    ]


def test_validate_checks_description_and_partials(tmp_path: Path):
    fields = {"name": "prd", "description": "", "partials": ["missing"]}
    issues = validate_skill_fields(fields, "prd", tmp_path)
    assert issues[0] == "description: must be a non-empty string"
    assert issues[1].startswith("partials: 'missing' has no file")


def test_validate_accepts_scripts_and_status(tmp_path: Path):
    fields = {
        "name": "prd",
        "description": "Write the PRD.",
        "partials": [],
        "scripts": ["work"],
        "status": "python {skill_dir}/scripts/work.py status",
    }
    assert validate_skill_fields(fields, "prd", tmp_path) == []


def test_validate_reports_bad_scripts_and_unlisted_status(tmp_path: Path):
    fields = {"name": "prd", "description": "Write.", "partials": [], "scripts": ["Bad"]}
    fields["status"] = "python {skill_dir}/scripts/work.py status"
    assert validate_skill_fields(fields, "prd", tmp_path) == [
        "scripts: 'Bad' is not a valid script name ([a-z][a-z0-9_]*)",
        "status: script 'work' is not listed in scripts",
    ]
