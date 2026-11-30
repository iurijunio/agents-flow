"""`.gitignore`: the kit's ignore lines in a marker block at the end of the file."""

from agents_flow.install.merge.block_merge import BlockMerge, merge_block
from agents_flow.install.merge.markers import Markers
from agents_flow.install.merge.prior import FIRST_INSTALL, PriorState
from agents_flow.install.merge.result import MergeResult

GITIGNORE_FILE = ".gitignore"
MARKERS = Markers(GITIGNORE_FILE, "# agents-flow:begin", "# agents-flow:end")


def merge_gitignore(
    before: str | None, lines: tuple[str, ...], prior: PriorState = FIRST_INSTALL
) -> MergeResult:
    """The kit block with `lines`; no lines removes it (uninstall)."""
    content = "\n".join(dict.fromkeys(lines))
    return merge_block(BlockMerge(MARKERS, before, content, at_top=False, created=prior.created))
