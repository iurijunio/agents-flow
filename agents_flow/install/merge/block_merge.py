"""Merge a kit marker block into a project text file and report it as a MergeResult."""

from dataclasses import dataclass

from agents_flow.install.merge.markers import Markers, check_block, with_block, without_block
from agents_flow.install.merge.result import KIND_MARKERS, MergeResult
from agents_flow.install.merge.text_style import NEW_FILE, apply_style, split_style


@dataclass(frozen=True)
class BlockMerge:
    """One block merge. Empty `content` removes the block; `created`: the kit made the file before."""

    markers: Markers
    before: str | None
    content: str
    at_top: bool = True
    created: bool = False


def new_body(request: BlockMerge, body: str) -> str:
    """The LF text after the merge, parsed back when it holds a block."""
    if not request.content:
        return without_block(request.markers, body)
    merged = with_block(request.markers, body, request.content, request.at_top)
    check_block(request.markers, merged, request.content)
    return merged


def merge_block(request: BlockMerge) -> MergeResult:
    """Add, replace or remove the kit block. A file the kit made and left empty is deleted."""
    body, style = split_style(request.before) if request.before is not None else ("", NEW_FILE)
    merged = new_body(request, body)
    created = request.before is None or request.created
    if not merged and created:
        after = None
    elif merged == body:
        after = request.before
    else:
        after = apply_style(merged, style)
    return MergeResult(request.markers.path, KIND_MARKERS, request.before, after, (), (), created=created)
