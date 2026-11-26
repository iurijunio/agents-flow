from agents_flow.hooks.text_lists import LISTED_ITEM_CAP, short_list


def test_short_list_counts_the_rest() -> None:
    assert short_list(["a", "b", "c"], 2) == "a, b and 1 more"


def test_default_cap() -> None:
    assert short_list([f"f{n}" for n in range(LISTED_ITEM_CAP + 2)]).endswith(" and 2 more")


def test_empty_list_is_none() -> None:
    assert short_list([]) == "none"
