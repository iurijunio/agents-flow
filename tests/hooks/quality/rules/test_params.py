from agents_flow.formats.quality_rules import PARAMS
from agents_flow.hooks.quality.rules.params import check
from tests.hooks.quality.rules.rule_input import rule_input

WIDE = """
class Shop:
    def buy(self, a, b, c, d, e):
        return a

    def sell(self, a, b, c, d, e, f, *args, **kwargs):
        return a
"""


def test_self_and_star_args_do_not_count():
    found = check(rule_input(WIDE))
    assert [(item.rule, item.symbol, item.measure, item.limit) for item in found] == [
        (PARAMS, "Shop.sell", 6, 5)
    ]


def test_test_files_are_exempt():
    assert check(rule_input(WIDE, "tests/shop_cases.py")) == []


def test_keyword_only_and_positional_only_count():
    assert len(check(rule_input("def f(a, b, /, c, *, d, e, f):\n    return a\n"))) == 1
