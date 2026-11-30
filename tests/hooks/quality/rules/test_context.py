from agents_flow.hooks.quality.rules.context import qualified_functions
from tests.hooks.quality.rules.rule_input import rule_input


def test_qualified_names_follow_classes_and_nested_functions():
    source = rule_input(
        """
        class Shop:
            def buy(self):
                def inner():
                    return 1
                return inner

        async def run():
            return 2
        """
    )
    assert [name for name, _ in qualified_functions(source.tree)] == ["Shop.buy", "Shop.buy.inner", "run"]


def test_test_files_are_detected_by_folder_or_name():
    assert rule_input("x = 1\n", "tests/unit/helpers.py").is_test
    assert rule_input("x = 1\n", "src/test_app.py").is_test
    assert not rule_input("x = 1\n", "src/tests.py").is_test
