import pytest

from agents_flow.definitions.script_commands import check_scripts, check_status, script_command


def test_script_command_uses_the_marker():
    assert script_command("repo_map") == "python {skill_dir}/scripts/repo_map.py"


@pytest.mark.parametrize("value", [[], ["work"], ["work", "repo_map"]])
def test_valid_scripts_pass(value: list[str]):
    assert check_scripts(value) == []


@pytest.mark.parametrize("value", [["Work"], ["repo-map"], ["1st"], ["a/b"], [7]])
def test_invalid_script_names_fail(value: list[object]):
    assert check_scripts(value)[0].startswith(f"scripts: '{value[0]}' is not a valid script name")


def test_scripts_must_be_a_distinct_list():
    assert check_scripts("work") == ["scripts: must be a list of script names"]
    assert check_scripts(["work", "work"]) == ["scripts: names must be distinct"]


@pytest.mark.parametrize(
    "value",
    ["python {skill_dir}/scripts/work.py", "python {skill_dir}/scripts/work.py status --short"],
)
def test_valid_status_passes(value: str):
    assert check_status(value, ["work"]) == []


@pytest.mark.parametrize(
    "value",
    [
        "python work.py status",
        "python {skill_dir}/scripts/work.py status\nrm -rf x",
        "python {skill_dir}/scripts/work.py `x`",
        "python {skill_dir}/scripts/work.py status; rm",
        7,
    ],
)
def test_invalid_status_fails(value: object):
    assert check_status(value, ["work"])[0].startswith("status: must be one line")


def test_status_script_must_be_listed():
    issues = check_status("python {skill_dir}/scripts/product.py features", ["work"])
    assert issues == ["status: script 'product' is not listed in scripts"]


def test_script_must_be_a_module_of_skill_scripts():
    assert check_scripts(["no_such_script"]) == [
        "scripts: 'no_such_script' is not a module of agents_flow.skill_scripts"
    ]
