from agents_flow.install.merge.text_style import BOM, NEW_FILE, TextStyle, apply_style, split_style


def test_crlf_bom_and_final_newline_round_trip():
    text = BOM + "a\r\nb\r\n"
    body, style = split_style(text)
    assert body == "a\nb\n"
    assert style == TextStyle("\r\n", bom=True, final_newline=True)
    assert apply_style(body, style) == text


def test_a_missing_final_newline_stays_missing():
    body, style = split_style("a\nb")
    assert not style.final_newline
    assert apply_style(body + "c\n", style) == "a\nbc"


def test_new_files_use_lf_with_a_final_newline():
    assert apply_style("a", NEW_FILE) == "a\n"
    assert apply_style("", NEW_FILE) == ""
