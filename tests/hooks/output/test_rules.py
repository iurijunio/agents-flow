import pytest

from agents_flow.hooks.output.rules import is_important, is_search_command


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
