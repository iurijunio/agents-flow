"""Short unified diff of one file for the plan."""

import difflib

MAX_DIFF_LINES = 40
CONTEXT_LINES = 1


def short_diff(path: str, before: str | None, after: str | None, limit: int = MAX_DIFF_LINES) -> str:
    """Unified diff with one context line, cut after `limit` lines with a count of the rest."""
    lines = [
        line.rstrip("\r\n") + "\n"
        for line in difflib.unified_diff(
            (before or "").splitlines(keepends=True),
            (after or "").splitlines(keepends=True),
            fromfile="/dev/null" if before is None else f"a/{path}",
            tofile="/dev/null" if after is None else f"b/{path}",
            n=CONTEXT_LINES,
        )
    ]
    if len(lines) > limit:
        lines = [*lines[:limit], f"... {len(lines) - limit} more lines\n"]
    return "".join(lines)
