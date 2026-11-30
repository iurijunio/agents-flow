from agents_flow.hooks.quality.rules.import_alias import check
from tests.hooks.quality.rules.rule_input import rule_input


def test_short_alias_is_reported_with_the_imported_name():
    found = check(rule_input("import shop as sh\nfrom shop import cart as c\n"))
    assert [(item.line, item.symbol) for item in found] == [(1, "shop"), (2, "cart")]


def test_conventional_and_long_aliases_pass():
    text = "import numpy as np\nimport pandas as pd\nimport polars as pl\nimport shop as store\n"
    assert check(rule_input(text)) == []
