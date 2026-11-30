from agents_flow.install.merge.jsonc import is_jsonc, loads_jsonc, strip_comments


def test_comments_outside_strings_are_removed():
    text = '{"url": "http://x//y", /* block */ "a": 1 // line\n}'
    assert loads_jsonc(text) == {"url": "http://x//y", "a": 1}
    assert strip_comments('"a\\"//b"') == '"a\\"//b"'


def test_trailing_commas_are_accepted():
    assert loads_jsonc('{"a": [1, 2,],}') == {"a": [1, 2]}


def test_detection_by_suffix_or_comments():
    assert is_jsonc("opencode.jsonc", "{}")
    assert is_jsonc("opencode.json", '{// x\n"a": 1}')
    assert not is_jsonc("opencode.json", '{"a": 1}')
    assert not is_jsonc("opencode.json", "{bad")
