import pytest

from agents_flow.hooks.output.rules import is_file_read, is_important, is_search_command


@pytest.mark.parametrize(
    "line",
    [
        "FAILED tests/a.py::t",
        "E   assert 1 == 2",
        '  File "a.py", line 3, in f',
        "TypeError: bad",
        "2 errors",
    ],
)
def test_important_lines(line: str) -> None:
    assert is_important(line)


@pytest.mark.parametrize("line", ["collected 3 items", "tests/a.py ...", "Downloading wheel"])
def test_plain_lines(line: str) -> None:
    assert not is_important(line)


@pytest.mark.parametrize(
    "command", ["rg foo", "grep -rn x .", "cd src && rg x", "git grep y", "Select-String a"]
)
def test_search_commands(command: str) -> None:
    assert is_search_command(command)


@pytest.mark.parametrize("command", ["pytest -q", "npm test | grep FAIL", "git status"])
def test_other_commands(command: str) -> None:
    assert not is_search_command(command)


@pytest.mark.parametrize(
    "command",
    [
        "cat .agents/skills/x/SKILL.md",
        "Get-Content -LiteralPath 'a.md' -TotalCount 35",
        "Get-Content a.md | Select-Object -Skip 35",
        "sed -n 1,80p src/a.py",
        "head -50 a.py; tail -20 b.py",
    ],
)
def test_file_reads(command: str) -> None:
    assert is_file_read(command)


@pytest.mark.parametrize(
    "command", ["pytest -q", "cat a.log | grep x", "sed -i s/a/b/ f", "cat a && pytest", "type"]
)
def test_not_file_reads(command: str) -> None:
    assert not is_file_read(command)
