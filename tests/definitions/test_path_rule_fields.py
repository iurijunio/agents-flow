import pytest

from agents_flow.definitions.path_rule_fields import MAX_BODY_LINES, check_body, check_paths, validate_rule


@pytest.mark.parametrize("glob", ["docs/work/**", "**/*.sql", "src/{a,b}/*.py", "Makefile"])
def test_valid_globs_pass(glob: str):
    assert check_paths([glob]) == []


@pytest.mark.parametrize("glob", ["/abs/**", "a?.py", "[ab].py", "a**/b", "{a}", "", 7])
def test_invalid_globs_fail(glob: object):
    assert check_paths([glob])[0].startswith(f"paths: '{glob}' is not a valid glob")


@pytest.mark.parametrize("value", [[], "db/**"])
def test_paths_must_be_a_non_empty_list(value: object):
    assert check_paths(value) == ["paths: must be a non-empty list of globs"]


def test_body_line_limit():
    assert check_body("x\n" * MAX_BODY_LINES) == []
    assert check_body("x\n" * (MAX_BODY_LINES + 1)) == [f"body: has 41 lines (max {MAX_BODY_LINES})"]
    assert check_body("\n \n") == ["body: must not be empty"]


def test_validate_reports_name_unknown_and_missing_keys():
    assert validate_rule({"name": "Tests", "scope": "x"}, "Body.", "tests") == [
        "paths: required key is missing",
        "scope: unknown key",
        "name: must be 1-64 characters of [a-z0-9-]",
    ]
