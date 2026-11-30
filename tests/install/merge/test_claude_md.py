from agents_flow.install.merge.claude_md import POINTER_ENTRY, merge_claude, move_offer, remove_claude
from agents_flow.install.merge.prior import PriorState


def test_a_new_claude_md_is_the_pointer():
    result = merge_claude(None)
    assert result.after == "@AGENTS.md\n"
    assert result.created
    assert result.entries == (POINTER_ENTRY,)


def test_the_pointer_becomes_the_first_line_once():
    first = merge_claude("Use Claude.\r\n")
    assert first.after == "@AGENTS.md\r\nUse Claude.\r\n"
    again = merge_claude(first.after, PriorState(first.entries))
    assert again.after == first.after
    assert again.entries == (POINTER_ENTRY,)


def test_a_pointer_the_project_had_is_not_owned():
    result = merge_claude("@AGENTS.md\nmore\n")
    assert result.after == "@AGENTS.md\nmore\n"
    assert result.entries == ()
    assert remove_claude(result.after, PriorState(result.entries)).after == "@AGENTS.md\nmore\n"


def test_after_a_move_claude_md_is_only_the_pointer():
    assert merge_claude("Old rules.\n", moved=True).after == "@AGENTS.md\n"


def test_move_offer_only_without_agents_md_and_with_content():
    assert move_offer(None, "Old rules.\n") == "Old rules.\n"
    assert move_offer(None, "@AGENTS.md\nOld rules.\n") == "Old rules.\n"
    assert move_offer(None, "@AGENTS.md\n") == ""
    assert move_offer(None, None) == ""
    assert move_offer("mine", "Old rules.\n") == ""


def test_removal_drops_the_owned_pointer_or_the_created_file():
    added = merge_claude("Use Claude.\n")
    assert remove_claude(added.after, PriorState(added.entries)).after == "Use Claude.\n"
    created = merge_claude(None)
    assert remove_claude(created.after, PriorState(created.entries, created=True)).after is None
    moved = merge_claude("Old.\n", moved=True)
    assert remove_claude(moved.after, PriorState(moved.entries)).after == "@AGENTS.md\n"
    assert remove_claude(None, PriorState()).after is None
