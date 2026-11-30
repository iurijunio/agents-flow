import pytest

from agents_flow.install.merge.prior import FIRST_INSTALL, PriorState
from agents_flow.install.merge.result import MergeError, OwnedEntry


def test_first_install_owns_nothing_and_keeps_the_user_value():
    assert FIRST_INSTALL.choice("/a") == "user"
    assert FIRST_INSTALL.owned_value("/a") == (False, None)
    assert not FIRST_INSTALL.owns_item("/a", 1)


def test_owned_keys_and_items_are_told_apart():
    prior = PriorState((OwnedEntry("/a", 1), OwnedEntry("/b", 2, in_array=True)), {"/a": "kit"})
    assert prior.owned_value("/a") == (True, 1)
    assert prior.owned_value("/b") == (False, None)
    assert prior.owns_item("/b", 2)
    assert prior.choice("/a") == "kit"


def test_an_unknown_choice_is_an_error():
    with pytest.raises(MergeError, match="/a"):
        PriorState(choices={"/a": "mine"})
