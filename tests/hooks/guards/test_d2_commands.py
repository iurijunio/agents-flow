import pytest

from agents_flow.hooks.guards.d2_commands import (
    DELETE,
    FORCE_PUSH,
    INSTALL,
    MAX_DEPTH,
    NO_VERIFY,
    PUSH,
    WHAT,
    CommandRules,
    Finding,
    command_rules,
    findings,
    git_subcommand,
)
from agents_flow.permissions.rules import Category, read_rules
from tests.hooks.conftest import RULES_FIXTURE

RULES = command_rules(read_rules(RULES_FIXTURE))


@pytest.mark.parametrize(
    ("command", "what"),
    [
        ("git push", PUSH),
        ("git -C repo -c user.name=x push origin main", PUSH),
        ("git --git-dir .git push", PUSH),
        ("git push origin main --force", FORCE_PUSH),
        ("git push -f", FORCE_PUSH),
        ("git push origin +main", FORCE_PUSH),
        ("git push --force-with-lease", FORCE_PUSH),
        ("npm install left-pad", INSTALL),
        ("python -m pip install requests", INSTALL),
        ("npm -g install foo", INSTALL),
        ("pip --quiet install x", INSTALL),
        ("git rebase -i main", WHAT[Category.BRANCH]),
        ("alembic upgrade head", WHAT[Category.MIGRATION]),
        ("npx create-thing app", INSTALL),
        ("pnpm dlx tool", INSTALL),
        ("yarn dlx tool", INSTALL),
        ("bunx tool", INSTALL),
        ("uvx ruff", INSTALL),
        ("uv tool run ruff", INSTALL),
        ("pipx run black", INSTALL),
        ("npm exec tool", INSTALL),
    ],
)
def test_push_and_install(command, what):
    assert [found.what for found in findings(command, RULES)] == [what]


@pytest.mark.parametrize(
    ("command", "targets"),
    [
        ("rm -rf build", ("build",)),
        ("Remove-Item -Recurse old", ("old",)),
        ("del a.txt", ("a.txt",)),
        ("rmdir out", ("out",)),
        ("git -C repo rm old.py", ("old.py",)),
        ("bash -lc 'rm -rf x'", ("x",)),
        ('pwsh -NoProfile -Command "Remove-Item a"', ("a",)),
        ("cmd /c del a.txt", ("a.txt",)),
        ("ls | xargs rm", ()),
    ],
)
def test_deletes_keep_their_targets(command, targets):
    assert findings(command, RULES) == [Finding(DELETE, targets)]


@pytest.mark.parametrize(
    "command",
    [
        "python -c \"import shutil; shutil.rmtree('x')\"",
        "python3 -c \"import os; os.remove('a')\"",
        "python -c \"from pathlib import Path; Path('a').unlink()\"",
        "node -e \"require('fs').rmSync('d', {recursive: true})\"",
        "find . -name '*.pyc' -delete",
        "find . -name x -exec rm {} +",
    ],
)
def test_delete_scripts_have_unknown_targets(command):
    assert findings(command, RULES) == [Finding(DELETE)]


@pytest.mark.parametrize(
    "command",
    [
        "git status",
        "git commit -m push",
        "git -C rm log",
        "pytest -q",
        "npm run build",
        "echo rm",
        "python -c 'print(1)'",
        "bash -c 'ls -la'",
    ],
)
def test_other_commands_have_no_findings(command):
    assert findings(command, RULES) == []


def test_deep_nesting_counts_as_a_delete():
    assert findings("ls", RULES, depth=MAX_DEPTH + 1) == [Finding(DELETE)]


def test_git_subcommand_skips_global_options():
    assert git_subcommand(["git", "-C", "d", "--no-pager", "log", "-1"]) == ("log", ["-1"])
    assert git_subcommand(["ls"]) == ("", [])


def test_command_rules_put_longer_prefixes_first():
    prefixes = [prefix for prefix, _ in RULES.prefixes]
    assert prefixes == sorted(prefixes, key=len, reverse=True)
    assert ("remove-item",) in prefixes


def test_program_names_ignore_case_and_exe():
    assert findings("REMOVE-ITEM a", RULES) == [Finding(DELETE, ("a",))]
    assert findings("git.exe push", RULES) == [Finding(PUSH)]


def test_without_rules_only_shell_cases_remain():
    empty = CommandRules()
    assert findings("npm install x", empty) == []
    assert findings("git push --force", empty) == [Finding(FORCE_PUSH)]
    assert findings("find . -delete", empty) == [Finding(DELETE)]


def test_rule_categories_are_recorded():
    assert RULES.categories == frozenset(Category)
    no_delete = command_rules(rule for rule in read_rules(RULES_FIXTURE) if rule.id != "delete")
    assert Category.DELETE not in no_delete.categories
    assert findings("find . -delete", no_delete) == []


@pytest.mark.parametrize(
    "command",
    ["git commit --no-verify", "git commit -m fix -n", "git -C repo commit -nm fix", "git commit -an -m x"],
)
def test_commit_skipping_hooks_is_found(command):
    assert findings(command, RULES) == [Finding(NO_VERIFY)]


def test_no_verify_rule_off_drops_the_flag_check():
    rules = command_rules(rule for rule in read_rules(RULES_FIXTURE) if rule.id != "no-verify")
    assert Category.COMMIT not in rules.categories
    assert findings("git commit --no-verify", rules) == []
