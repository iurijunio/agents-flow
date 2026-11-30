from agents_flow.install.merge.block_merge import BlockMerge, merge_block
from agents_flow.install.merge.markers import Markers

MARKERS = Markers("f.txt", "# b", "# e")


def test_crlf_is_kept_and_a_rerun_changes_nothing():
    first = merge_block(BlockMerge(MARKERS, "mine\r\n", "kit"))
    assert first.after == "# b\r\nkit\r\n# e\r\n\r\nmine\r\n"
    assert first.kind == "markers"
    again = merge_block(BlockMerge(MARKERS, first.after, "kit"))
    assert again.after == first.after


def test_removal_deletes_only_a_file_the_kit_created():
    created = merge_block(BlockMerge(MARKERS, None, "kit"))
    assert created.created
    assert merge_block(BlockMerge(MARKERS, created.after, "", created=True)).after is None
    kept = merge_block(BlockMerge(MARKERS, "# b\nkit\n# e\n", ""))
    assert kept.after == ""
