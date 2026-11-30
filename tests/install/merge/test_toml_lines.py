import pytest

from agents_flow.install.merge.result import MergeError
from agents_flow.install.merge.toml_lines import header_index, is_kit_line, key_index, kit_line, literal

LINES = ['model = "o3"', "[a.b]", "c = 1", '"d".e = 2', "[[servers]]", "c = 3"]
TABLE_KEY, QUOTED_KEY = 2, 3


def test_literals():
    assert literal(True) == "true"
    assert literal(3) == "3"
    assert literal('on "x"') == '"on \\"x\\""'
    with pytest.raises(MergeError):
        literal([1])


def test_headers_and_keys_are_found_in_their_table():
    assert header_index(LINES, ("a", "b")) == 1
    assert header_index(LINES, ("x",)) is None
    assert key_index(LINES, ("a", "b", "c")) == TABLE_KEY
    assert key_index(LINES, ("a", "b", "d", "e")) == QUOTED_KEY
    assert key_index(LINES, ("model",)) == 0
    assert key_index(LINES, ("c",)) is None


def test_kit_lines_carry_the_mark():
    line = kit_line("network_access ", False)
    assert line == "network_access = false  # agents-flow"
    assert is_kit_line(line)
    assert not is_kit_line("c = 1")
