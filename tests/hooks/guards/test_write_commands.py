import pytest

from agents_flow.hooks.guards.write_commands import Role, command_targets, role
from agents_flow.hooks.shell_words import words


def targets(command):
    return command_targets(words(command))


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("Set-Content -LiteralPath 'db/m.sql' -Value 'x'", ["db/m.sql"]),
        ("set-content db/m.sql x", ["db/m.sql"]),
        ("Add-Content -Value x -Path a.txt,b.txt", ["a.txt", "b.txt"]),
        ("Out-File -FilePath:o.txt -Encoding utf8", ["o.txt"]),
        ("Out-File -Append -LP o.txt", ["o.txt"]),
        ("New-Item -ItemType File -Path db/m.sql -Force", ["db/m.sql"]),
        ("ni -Path db/migrations -Name 3.sql", ["db/migrations/3.sql"]),
        ("New-Item -Name 3.sql", ["3.sql"]),
        ("Tee-Object -FilePath t.txt", ["t.txt"]),
        ("SET-CONTENT -Path a.txt", ["a.txt"]),
        ("sc db/m.sql x", ["db/m.sql"]),
        ("Rename-Item db/migrations/1.sql 2.sql", ["db/migrations/2.sql"]),
        (r"Rename-Item -NewName 2.sql -LiteralPath db\1.sql", ["db/2.sql"]),
        ("ren a.txt b.txt", ["b.txt"]),
    ],
)
def test_powershell_writers(command, expected):
    assert targets(command) == expected


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("Copy-Item a.sql -Destination db/migrations", ["db/migrations", "db/migrations/a.sql"]),
        ("Move-Item -Path a.sql b.sql", ["b.sql", "b.sql/a.sql"]),
        ("copy /Y a.sql b.sql", ["b.sql", "b.sql/a.sql"]),
        ("cpi -LiteralPath x/a.json -Dest api/", ["api/", "api/a.json"]),
        ("cp -r src/a.json api/", ["api/", "api/a.json"]),
        ("mv a b c", ["c", "c/a", "c/b"]),
        ("cp -t api a.json", ["api", "api/a.json"]),
        ("cp --target-directory=api a.json", ["api", "api/a.json"]),
        ("cp -S .bak a b", ["b", "b/a"]),
        ("cp -- -a b", ["b", "b/-a"]),
        ("cp -Destination api a.json", ["api", "api/a.json"]),
        ("cp -De api a.json", ["api", "api/a.json"]),
        ("cp -d a b", ["b", "b/a"]),
        ("cp only", []),
    ],
)
def test_copy_and_move_destinations(command, expected):
    assert targets(command) == expected


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("sed -i s/a/b/ f1 f2", ["f1", "f2"]),
        ("sed -i.bak -e s/a/b/ f1", ["f1"]),
        ("sed --in-place --expression=s/a/b/ f1", ["f1"]),
        ("sed -ni p f1", ["f1"]),
        ("sed s/a/b/ f1", []),
    ],
)
def test_sed_in_place(command, expected):
    assert targets(command) == expected


def test_tee_files():
    assert targets("tee -a a.txt b.txt") == ["a.txt", "b.txt"]


def test_other_commands_write_nothing():
    assert targets("cat a.txt") == []


@pytest.mark.parametrize(
    ("flag", "kind"),
    [
        ("-LiteralPath", Role.PATH),
        ("-Lit", Role.PATH),
        ("-pa", Role.SWITCH),
        ("-Dest", Role.DESTINATION),
        ("-f", Role.SWITCH),
    ],
)
def test_parameter_prefixes(flag, kind):
    assert role(flag) is kind
