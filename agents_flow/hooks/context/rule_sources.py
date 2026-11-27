"""What the path rules hook can inject: the vendored path rules and the constitution articles.

Path rules live in `.agents-flow/rules/<name>.md`, copied unchanged from `kit/rules/` by the
renderer and parsed with the kit's own rule parser (`definitions/path_rule_loader.py`). A file that
cannot be read or breaks the format is logged and skipped. Constitution articles come from
`docs/constitution.md`; only articles with paths are injected, since an article without paths
covers every file.
"""

import logging
from dataclasses import dataclass
from pathlib import Path

from agents_flow.config.paths import path_rules_folder
from agents_flow.definitions.model import DefinitionError
from agents_flow.definitions.path_rule_loader import parse_path_rule
from agents_flow.hooks.context.constitution_format import CONSTITUTION_FILE, is_removed, parse_articles
from agents_flow.hooks.path_globs import matches

LOGGER = logging.getLogger(__name__)
RULE_SUFFIX = ".md"


@dataclass(frozen=True)
class Snippet:
    """One injectable text. `key` names it in the session state; `lines` is the injected text."""

    key: str
    paths: tuple[str, ...]
    lines: tuple[str, ...]

    def covers(self, rel_paths: list[str]) -> bool:
        """True when one of the project-relative paths matches the snippet's globs."""
        return any(matches(rel, self.paths) for rel in rel_paths)


def read_text(path: Path) -> str | None:
    """The file text, or None (logged) when it cannot be read."""
    try:
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as error:
        LOGGER.warning("agents-flow: %s unreadable, skipped: %s", path, error)
        return None


def rule_snippet(path: Path) -> Snippet | None:
    """The snippet of one rule file, or None (logged) when it breaks the format."""
    text = read_text(path)
    if text is None:
        return None
    try:
        rule = parse_path_rule(text, path.stem, path)
    except DefinitionError as error:
        LOGGER.warning("agents-flow: path rule skipped: %s", "; ".join(error.issues))
        return None
    lines = (f"Path rule `{rule.name}`:", *rule.body.strip().splitlines())
    return Snippet(f"rule:{rule.name}", rule.paths, lines)


def rule_snippets(root: Path) -> list[Snippet]:
    """Every valid path rule, sorted by file name."""
    folder = path_rules_folder(root)
    if not folder.is_dir():
        return []
    found = (rule_snippet(path) for path in sorted(folder.glob("*" + RULE_SUFFIX)))
    return [snippet for snippet in found if snippet is not None]


def article_snippets(root: Path) -> list[Snippet]:
    """Every constitution article with paths that is not removed, in file order."""
    path = root / CONSTITUTION_FILE
    text = read_text(path) if path.is_file() else None
    if text is None:
        return []
    return [
        Snippet(f"article:{article.id}", article.paths, (f"Constitution {article.text.removeprefix('- ')}",))
        for article in parse_articles(text)
        if article.paths and not is_removed(article)
    ]
