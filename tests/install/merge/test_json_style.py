import pytest

from agents_flow.install.merge.json_style import detect_indent, dump


@pytest.mark.parametrize(
    ("body", "indent"),
    [('{\n    "a": 1\n}\n', 4), ('{\n\t"a": 1\n}\n', "\t"), ('{"a": 1}\n', None), ("{\n}\n", 2), ("", 2)],
)
def test_indent_is_read_from_the_first_indented_line(body, indent):
    assert detect_indent(body) == indent


def test_dump_keeps_key_order_and_non_ascii():
    assert dump({"b": "é", "a": 1}, 2) == '{\n  "b": "é",\n  "a": 1\n}\n'
