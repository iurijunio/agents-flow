"""Articles of `docs/constitution.md`.

An article is one list line: `- C<n> <rule>`, then a check suffix and an optional paths suffix
(an em dash, then `check:` or `paths:`). The id may also be bold (`- **C<n>** ...`). A removed
article keeps its id and adds an em dash and `removed`. The paths suffix is last; its globs are
comma-separated (see `agents_flow/hooks/path_globs.py`). An article without paths covers every
file.
"""

import re
from dataclasses import dataclass

from agents_flow.hooks.path_globs import split_globs

CONSTITUTION_FILE = "docs/constitution.md"
ARTICLE = re.compile(r"^- (?:\*\*(C\d+)\*\*|(C\d+))(?=\s|$)")
EM_DASH = "—"
PATHS_SUFFIX = re.compile(rf"\s+{EM_DASH}\s+paths:\s*(.*)$")
REMOVED = re.compile(rf"\s{EM_DASH}\s+removed\b")


@dataclass(frozen=True)
class Article:
    """One article. `text` is its line without the paths suffix; `line` is 1-based."""

    id: str
    text: str
    paths: tuple[str, ...]
    line: int


def parse_article(line: str, number: int) -> Article | None:
    """The article on one line, or None when the line is not an article."""
    found = ARTICLE.match(line)
    if found is None:
        return None
    text = line.rstrip()
    suffix = PATHS_SUFFIX.search(text)
    paths = split_globs(suffix.group(1)) if suffix else ()
    if suffix:
        text = text[: suffix.start()]
    return Article(found.group(1) or found.group(2), text, paths, number)


def parse_articles(text: str) -> list[Article]:
    """Every article in file order."""
    parsed = (parse_article(line, number) for number, line in enumerate(text.splitlines(), start=1))
    return [article for article in parsed if article is not None]


def is_removed(article: Article) -> bool:
    """True for an article marked removed (its id stays, with an em dash and `removed`)."""
    return REMOVED.search(article.text) is not None
