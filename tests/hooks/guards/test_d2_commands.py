import pytest

from agents_flow.hooks.guards.d2_commands import (
    DELETE,
    FORCE_PUSH,
    INSTALL,
    MAX_DEPTH,
    PUSH,
    Finding,
    findings,
    git_subcommand,
)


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
    assert [found.what for found in findings(command)] == [what]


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
    assert findings(command) == [Finding(DELETE, targets)]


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
    assert findings(command) == [Finding(DELETE)]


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
    assert findings(command) == []


def test_deep_nesting_counts_as_a_delete():
    assert findings("ls", depth=MAX_DEPTH + 1) == [Finding(DELETE)]


def test_git_subcommand_skips_global_options():
    assert git_subcommand(["git", "-C", "d", "--no-pager", "log", "-1"]) == ("log", ["-1"])
    assert git_subcommand(["ls"]) == ("", [])
