"""Path globs of path rules, constitution articles and secrets.

A path is project-relative with forward slashes. The glob subset: `**` (a whole segment: any
number of folders, also none), `*` (any text inside one segment) and `{a,b}` (alternatives, not
nested). A glob without `/` matches only at the project root.
"""

import functools
import re
from collections.abc import Sequence

BRACES = re.compile(r"\{([^{}]*)\}")
FORBIDDEN = frozenset("?[]\\")


def split_globs(text: str) -> tuple[str, ...]:
    """Comma-separated globs; commas inside braces stay in their glob. Empty items are dropped."""
    found: list[str] = []
    current = ""
    depth = 0
    for char in text:
        depth += {"{": 1, "}": -1}.get(char, 0)
        if char == "," and depth == 0:
            found.append(current)
            current = ""
        else:
            current += char
    found.append(current)
    return tuple(glob.strip() for glob in found if glob.strip())


def braces_valid(glob: str) -> bool:
    """True when every brace pair is closed, not nested and holds at least two alternatives."""
    depth = 0
    for char in glob:
        depth += {"{": 1, "}": -1}.get(char, 0)
        if depth not in (0, 1):
            return False
    return depth == 0 and all("," in group for group in BRACES.findall(glob))


def is_valid_glob(glob: str) -> bool:
    """True for a relative glob in the subset: `**` only as a whole segment, no `?`, `[` or `\\`."""
    if not glob or glob.startswith("/") or FORBIDDEN & set(glob) or not braces_valid(glob):
        return False
    segments = glob.split("/")
    return all(segment and ("**" not in segment or segment == "**") for segment in segments)


def expand(glob: str) -> list[str]:
    """Every alternative of the brace groups: `src/{a,b}.py` gives `src/a.py` and `src/b.py`."""
    found = BRACES.search(glob)
    if found is None:
        return [glob]
    head, tail = glob[: found.start()], glob[found.end() :]
    return [text for option in found.group(1).split(",") for text in expand(head + option + tail)]


def segment_pattern(segment: str) -> str:
    """Regex of one segment: `*` is any text without `/`."""
    return "[^/]*".join(re.escape(piece) for piece in segment.split("*"))


def glob_pattern(glob: str) -> str:
    """Regex of one brace-free glob."""
    segments = glob.split("/")
    last = len(segments) - 1
    pattern = ""
    for index, segment in enumerate(segments):
        if segment == "**":
            pattern += ".*" if index == last else "(?:[^/]+/)*"
        else:
            pattern += segment_pattern(segment) + ("" if index == last else "/")
    return pattern


@functools.cache
def compiled(glob: str) -> re.Pattern[str]:
    """One regex for the glob and its brace alternatives."""
    return re.compile("|".join(f"(?:{glob_pattern(option)})" for option in expand(glob)))


def matches(path: str, globs: Sequence[str]) -> bool:
    """True when the project-relative path matches one of the globs. Invalid globs match nothing."""
    clean = path.removeprefix("./")
    return any(is_valid_glob(glob) and compiled(glob).fullmatch(clean) for glob in globs)
