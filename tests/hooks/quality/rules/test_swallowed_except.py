import pytest

from agents_flow.hooks.quality.rules.swallowed_except import check
from tests.hooks.quality.rules.rule_input import rule_input


def handler(body: str, mark: str = "") -> str:
    return f"def run():\n    try:\n        go()\n    except ValueError:{mark}\n        {body}\n"


@pytest.mark.parametrize("body", ["pass", "continue", "break", "return", "return None", "...", "'text'"])
def test_quiet_handlers_are_reported(body):
    found = check(rule_input(handler(body)))
    assert [(item.line, item.symbol) for item in found] == [(4, "run")]


@pytest.mark.parametrize("body", ["raise", "log(error)", "return 0"])
def test_handlers_that_act_pass(body):
    assert check(rule_input(handler(body))) == []


def test_swallow_mark_on_the_except_line_passes():
    assert check(rule_input(handler("pass", "  # swallow: optional file"))) == []


def test_bare_except_is_reported_even_when_it_acts():
    text = "try:\n    go()\nexcept:\n    raise\n"
    assert [item.line for item in check(rule_input(text))] == [3]
