import pytest

from agents_flow.hooks.shell_words import (
    command_words,
    normalized,
    operands,
    pipelines,
    program_name,
    stages,
    without_prefixes,
    words,
)


def test_words_keep_backslashes_and_drop_quotes():
    assert words(r'del "C:\tmp\a b.txt" x') == ["del", r"C:\tmp\a b.txt", "x"]


def test_unbalanced_quote_falls_back_to_plain_split():
    assert words('echo "oops') == ["echo", '"oops']


def test_command_words_drop_env_and_wrappers():
    assert command_words("CI=1 sudo rm -rf x") == ["rm", "-rf", "x"]


def test_without_prefixes_takes_a_word_list():
    assert without_prefixes(["CI=1", "sudo", "tee", "x"]) == ["tee", "x"]


def test_pipelines_split_lists_and_pipes():
    assert pipelines("cd a && cat f | head; ls") == [[["cd", "a"]], [["cat", "f"], ["head"]], [["ls"]]]


def test_separators_inside_quotes_are_text():
    assert pipelines("python -c \"import os; os.remove('a|b')\" && ls") == [
        [["python", "-c", "import os; os.remove('a|b')"]],
        [["ls"]],
    ]


def test_stages_flatten_pipelines():
    assert stages("a || b | c") == [["a"], ["b"], ["c"]]


@pytest.mark.parametrize(("stage", "skip", "expected"), [(["rm", "-f", "a", "b"], 1, ["a", "b"])])
def test_operands_skip_flags(stage, skip, expected):
    assert operands(stage, skip) == expected


def test_normalized_collapses_white_space():
    assert normalized("  pytest   -q\n tests ") == "pytest -q tests"


def test_program_name_ignores_case_and_exe():
    assert program_name("Get-Content.EXE") == "get-content"
