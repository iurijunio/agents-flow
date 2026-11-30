"""`AGENTS.md`: the kit text in a marker block at the top; the project text stays below it."""

from dataclasses import replace

from agents_flow.install.merge.block_merge import BlockMerge, merge_block
from agents_flow.install.merge.markers import Markers, joined
from agents_flow.install.merge.prior import FIRST_INSTALL, PriorState
from agents_flow.install.merge.result import MergeResult

AGENTS_FILE = "AGENTS.md"
MARKERS = Markers(AGENTS_FILE, "<!-- agents-flow:begin -->", "<!-- agents-flow:end -->")
CODEX_LIMIT_BYTES = 32 * 1024


def merge_agents(
    before: str | None, kit_text: str, prior: PriorState = FIRST_INSTALL, moved: str = ""
) -> MergeResult:
    """The kit block at the top of `AGENTS.md`; empty `kit_text` removes it (uninstall).

    `moved` is `CLAUDE.md` content the user agreed to move below the block (AGENTS.md is absent).
    """
    text = joined([before or "", moved]) if moved else before
    result = merge_block(BlockMerge(MARKERS, text, kit_text, at_top=True, created=prior.created))
    created = before is None or prior.created
    return replace(result, before=before, created=created)


def size_warning(result: MergeResult) -> str | None:
    """A warning when the merged `AGENTS.md` passes the size Codex reads, else None."""
    return text_size_warning(result.after)


def text_size_warning(text: str | None) -> str | None:
    """A warning when an `AGENTS.md` text passes the size Codex reads, else None."""
    if text is None:
        return None
    size = len(text.encode("utf-8"))
    if size <= CODEX_LIMIT_BYTES:
        return None
    return f"{AGENTS_FILE} is {size} bytes; Codex reads only the first {CODEX_LIMIT_BYTES} bytes"
