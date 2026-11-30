import pytest

from agents_flow.install.merge.markers import Markers, check_block, joined, with_block, without_block
from agents_flow.install.merge.result import MergeError

MARKERS = Markers("f.md", "<!-- b -->", "<!-- e -->")


def test_block_goes_to_the_top_or_the_end():
    assert with_block(MARKERS, "mine\n", "kit", at_top=True) == "<!-- b -->\nkit\n<!-- e -->\n\nmine\n"
    assert with_block(MARKERS, "mine\n", "kit", at_top=False) == "mine\n\n<!-- b -->\nkit\n<!-- e -->\n"


def test_an_existing_block_is_replaced_in_place():
    text = "top\n\n<!-- b -->\nold\n<!-- e -->\n\nbottom\n"
    assert with_block(MARKERS, text, "new", at_top=True) == "top\n\n<!-- b -->\nnew\n<!-- e -->\n\nbottom\n"


def test_removal_leaves_the_project_text():
    assert without_block(MARKERS, "<!-- b -->\nkit\n<!-- e -->\n\nmine\n") == "mine\n"
    assert without_block(MARKERS, "<!-- b -->\nkit\n<!-- e -->\n") == ""


@pytest.mark.parametrize(
    "text", ["<!-- b -->\nx\n", "<!-- e -->\n<!-- b -->\n", "<!-- b -->\n<!-- b -->\n<!-- e -->"]
)
def test_broken_markers_are_errors(text):
    with pytest.raises(MergeError, match=r"f\.md"):
        with_block(MARKERS, text, "kit", at_top=True)


def test_check_block_parses_the_block_back():
    check_block(MARKERS, "<!-- b -->\nkit\n<!-- e -->\n", "kit")
    with pytest.raises(MergeError, match="parse back"):
        check_block(MARKERS, "<!-- b -->\nother\n<!-- e -->\n", "kit")


def test_joined_skips_empty_parts():
    assert joined(["", "a\n", "\n"]) == "a\n"
    assert joined([]) == ""
