import pytest

from agents_flow.hooks.guards.d2_commands import MAX_DEPTH
from agents_flow.hooks.guards.shell_writes import write_targets


@pytest.mark.parametrize(
    ("command", "targets"),
    [
        ("echo x > db/migrations/0002.sql", ["db/migrations/0002.sql"]),
        ("echo x >> log.txt", ["log.txt"]),
        ("echo x>a.txt", ["a.txt"]),
        ("make 2> err.txt", ["err.txt"]),
        ("make &> all.txt", ["all.txt"]),
        ("Get-Process *> out.txt", ["out.txt"]),
        ("echo x > 'db/m 1.sql'", ["db/m 1.sql"]),
        ("> first.txt echo x", ["first.txt"]),
    ],
)
def test_redirection_targets(command, targets):
    assert write_targets(command) == targets


@pytest.mark.parametrize("command", ["make 2>&1", "echo x >&2", 'echo "a > b.txt"', "echo 'x>y'"])
def test_no_file_redirection(command):
    assert write_targets(command) == []


def test_ordinary_targets_are_kept_for_the_caller():
    assert write_targets("ls > /dev/null 2>&1; dir *> $null") == ["/dev/null", "$null"]


def test_pipelines_and_chains():
    command = "cd a && cat f | tee out.txt; echo y > b.txt || cp a.sql c.sql"
    assert write_targets(command) == ["a/out.txt", "a/b.txt", "a/c.sql", "a/c.sql/a.sql"]


@pytest.mark.parametrize(
    "command",
    [
        "cd db/migrations && echo x > 0002.sql",
        "cd db; Set-Location migrations; tee 0002.sql",
        "pushd db/migrations && bash -c 'echo x > 0002.sql'",
    ],
)
def test_a_folder_change_applies_to_later_targets(command):
    assert write_targets(command) == ["db/migrations/0002.sql"]


def test_rooted_targets_ignore_the_folder_change():
    assert write_targets("cd db && echo x > /tmp/a && echo y > ~/b") == ["/tmp/a", "~/b"]


def test_both_outputs_into_a_file():
    assert write_targets("echo x >&db/m.sql") == ["db/m.sql"]


def test_redirection_is_not_a_copy_operand():
    assert write_targets("cp a b > log.txt") == ["log.txt", "b", "b/a"]


def test_wrappers_are_skipped():
    assert write_targets("CI=1 sudo tee /etc/x") == ["/etc/x"]


@pytest.mark.parametrize(
    "command",
    [
        "bash -c \"echo x >> 'db/m.sql'\"",
        'powershell -NoProfile -Command "Set-Content -Path db/m.sql -Value x"',
        "sh -c \"bash -c 'tee db/m.sql'\"",
    ],
)
def test_inline_shells(command):
    assert write_targets(command) == ["db/m.sql"]


def test_inline_code_is_out_of_scope():
    assert write_targets("python -c \"open('db/m.sql', 'w')\"") == []


def test_nesting_past_the_limit_is_not_searched():
    assert write_targets("tee a", depth=MAX_DEPTH) == ["a"]
    assert write_targets("tee a", depth=MAX_DEPTH + 1) == []


def test_backslashes_become_slashes():
    assert write_targets(r"echo x > db\migrations\1.sql") == ["db/migrations/1.sql"]
