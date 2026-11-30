from agents_flow.hooks.quality.rules.private_use import check
from tests.hooks.quality.rules.rule_input import rule_input


def symbols(text: str) -> list[str]:
    return [item.symbol for item in check(rule_input(text))]


def test_private_import_is_reported():
    assert symbols("from shop.cart import _total, total\n") == ["_total"]


def test_private_attribute_of_an_imported_module_is_reported():
    assert symbols("import shop.cart\nshop._secret()\n") == ["shop._secret"]


def test_dunder_and_own_attributes_pass():
    text = "from shop import __version__\n\nclass A:\n    def f(self):\n        return self._x\n"
    assert symbols(text) == []
