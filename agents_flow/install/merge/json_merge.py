"""Merge kit entries into a project JSON file, keeping its indent, key order, line endings and BOM.

JSONC (a `.jsonc` file, or JSON with comments) is never rewritten: the result is manual, with the
snippet the user adds. Every rewritten text is parsed back before it is returned.
"""

import copy
import json
from collections.abc import Callable
from dataclasses import dataclass

from agents_flow.install.merge.json_entries import apply_entries, missing_entries, remove_stale
from agents_flow.install.merge.json_style import DEFAULT_INDENT, detect_indent, dump
from agents_flow.install.merge.jsonc import is_jsonc, loads_jsonc
from agents_flow.install.merge.prior import FIRST_INSTALL, PriorState
from agents_flow.install.merge.result import (
    KIND_JSON,
    KIND_MANUAL,
    Conflict,
    MergeError,
    MergeResult,
    OwnedEntry,
)
from agents_flow.install.merge.text_style import NEW_FILE, apply_style, split_style

Arrange = Callable[[dict], tuple[OwnedEntry, ...]]


@dataclass(frozen=True)
class JsonMerge:
    """One JSON merge: the file, its text before (None: absent), the kit entries and the prior state.

    `arrange` runs after stale entries are removed and before the entries apply: it puts kit list
    items where order matters (OpenCode applies the last matching rule) and returns what it placed.
    """

    path: str
    before: str | None
    entries: tuple[OwnedEntry, ...]
    prior: PriorState = FIRST_INSTALL
    arrange: Arrange | None = None


def parse_object(path: str, body: str) -> dict:
    """The JSON object of a file. Raise MergeError naming the file."""
    try:
        data = json.loads(body)
    except json.JSONDecodeError as error:
        raise MergeError(f"{path}: {error}") from error
    if not isinstance(data, dict):
        raise MergeError(f"{path}: must hold a JSON object")
    return data


def edited(request: JsonMerge, document: dict) -> tuple[tuple[OwnedEntry, ...], tuple[Conflict, ...]]:
    """Apply the merge to the document in place. Return the owned entries and the conflicts."""
    remove_stale(document, request.prior, request.entries)
    placed = request.arrange(document) if request.arrange and request.entries else ()
    rest = tuple(entry for entry in request.entries if entry not in placed)
    owned, conflicts = apply_entries(document, rest, request.prior)
    return placed + owned, conflicts


REMOVE_NOTE = "Remove these agents-flow entries by hand:\n"


def snippet(request: JsonMerge) -> str:
    """What the user edits by hand: the kit entries to add as a JSON object, or on removal (no
    kit entries) the entries the kit wrote before, to remove."""
    document: dict = {}
    if request.entries:
        edited(JsonMerge(request.path, None, request.entries, arrange=request.arrange), document)
        return dump(document, DEFAULT_INDENT)
    if not request.prior.entries:
        return ""
    apply_entries(document, request.prior.entries, FIRST_INSTALL)
    return REMOVE_NOTE + dump(document, DEFAULT_INDENT)


def manual_result(request: JsonMerge) -> MergeResult:
    """A JSONC file: unchanged, with the snippet and the entries `status` checks."""
    return MergeResult(
        path=request.path,
        kind=KIND_MANUAL,
        before=request.before,
        after=request.before,
        entries=request.entries,
        conflicts=(),
        snippet=snippet(request),
        created=False,
    )


def written_text(request: JsonMerge, document: dict, unchanged: bool) -> str | None:
    """The new file text; None when a file the kit created is left empty."""
    if not document and request.prior.created and not request.entries:
        return None
    if unchanged and request.before is not None:
        return request.before
    body, style = split_style(request.before) if request.before is not None else ("", NEW_FILE)
    text = apply_style(dump(document, detect_indent(body)), style)
    if parse_object(request.path, split_style(text)[0]) != document:
        raise MergeError(f"{request.path}: the merged file does not parse back")
    return text


def merge_json(request: JsonMerge) -> MergeResult:
    """Merge the kit entries into the file. Raise MergeError on a file that cannot be merged."""
    body = split_style(request.before)[0] if request.before is not None else "{}"
    if request.before is not None and is_jsonc(request.path, body):
        return manual_result(request)
    document = parse_object(request.path, body)
    original = copy.deepcopy(document)
    owned, conflicts = edited(request, document)
    after = written_text(request, document, unchanged=document == original)
    if request.before is None and not request.entries:
        after = None
    return MergeResult(
        path=request.path,
        kind=KIND_JSON,
        before=request.before,
        after=after,
        entries=owned,
        conflicts=conflicts,
        created=request.before is None or request.prior.created,
    )


def manual_missing(text: str, entries: tuple[OwnedEntry, ...]) -> tuple[OwnedEntry, ...]:
    """The kit entries a manual (JSONC) file still lacks. Raise MergeError when it does not parse."""
    try:
        document = loads_jsonc(split_style(text)[0])
    except ValueError as error:
        raise MergeError(f"cannot read the JSONC file: {error}") from error
    if not isinstance(document, dict):
        raise MergeError("the JSONC file must hold an object")
    return missing_entries(document, entries)
