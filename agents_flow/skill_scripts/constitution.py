"""`constitution` skill script: check `docs/constitution.md` and pick the articles for some files.

Commands: check, relevant. Article format: `agents_flow/formats/constitution_format.py`.
"""

import argparse
import re
from collections import Counter
from pathlib import Path

from agents_flow.config.paths import CONSTITUTION_DOC
from agents_flow.formats.constitution_format import EM_DASH, Article, is_removed, parse_articles
from agents_flow.formats.path_globs import is_valid_glob, matches
from agents_flow.hooks.project_paths import relative
from agents_flow.skill_scripts.common import doc_files
from agents_flow.skill_scripts.common.errors import UsageError
from agents_flow.skill_scripts.common.script_io import EXIT_OK, emit, parse_args, report, usage_error

ARTICLE_CAP = 15
CONSTITUTION = CONSTITUTION_DOC.as_posix()
CHECK_SUFFIX = re.compile(rf"\s{EM_DASH}\s+check:\s*\S")
FORMAT_HELP = f"`- C<n> <rule> {EM_DASH} check: <how to check it>`"


def live_articles(articles: list[Article]) -> list[Article]:
    """Articles that are not marked removed."""
    return [article for article in articles if not is_removed(article)]


def article_faults(article: Article) -> list[str]:
    """A missing check, or a glob outside the supported subset."""
    where = f"{CONSTITUTION}:{article.line}"
    faults = (
        []
        if CHECK_SUFFIX.search(article.text)
        else [f"{where}: {article.id} has no check (use {FORMAT_HELP})."]
    )
    faults += [
        f"{where}: {article.id} glob '{glob}' is not supported (use `**`, `*` and `{{a,b}}` only)."
        for glob in article.paths
        if not is_valid_glob(glob)
    ]
    return faults


def constitution_faults(text: str) -> list[str]:
    """Every fault: too many articles, repeated ids, missing checks, bad globs."""
    articles = parse_articles(text)
    live = live_articles(articles)
    faults = [] if articles else [f"{CONSTITUTION}: no article (add {FORMAT_HELP})."]
    if len(live) > ARTICLE_CAP:
        faults.append(
            f"{CONSTITUTION}: {len(live)} articles; keep at most {ARTICLE_CAP} (merge or remove some)."
        )
    counts = Counter(article.id for article in articles)
    faults += [
        f"{CONSTITUTION}: {name} is used twice (give it a new id)." for name, n in counts.items() if n > 1
    ]
    return faults + [fault for article in live for fault in article_faults(article)]


def constitution_text(root: Path) -> str | None:
    """The constitution text, or None when the file is missing."""
    return doc_files.read_text(root / CONSTITUTION_DOC)


def check(args: argparse.Namespace, root: Path) -> int:
    text = constitution_text(root)
    if text is None:
        return report([f"{CONSTITUTION} is missing (run the constitution skill)."])
    return report(constitution_faults(text))


def relevant_articles(text: str, files: list[str], root: Path) -> list[Article]:
    """Live articles whose globs match one of the files, plus live articles without paths."""
    paths = [relative(name, root, root) for name in files]
    return [
        article
        for article in live_articles(parse_articles(text))
        if not article.paths or any(matches(path, article.paths) for path in paths)
    ]


def relevant(args: argparse.Namespace, root: Path) -> int:
    """Print the article lines that apply to the files."""
    found = relevant_articles(constitution_text(root) or "", args.files, root)
    emit([article.text for article in found] or [f"No articles in {CONSTITUTION} apply."])
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="constitution.py", description=f"Check and query {CONSTITUTION}.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help=f"check the format and the {ARTICLE_CAP}-article cap").set_defaults(
        run=check
    )
    picking = commands.add_parser("relevant", help="articles that apply to the files")
    picking.add_argument("files", nargs="+", help="project-relative file paths")
    picking.set_defaults(run=relevant)
    return parser


def main(argv: list[str], root: Path) -> int:
    """Run one command; exit 0 pass, 1 fault, 2 usage error."""
    args = parse_args(build_parser(), argv)
    if isinstance(args, int):
        return args
    try:
        return args.run(args, root)
    except UsageError as error:
        return usage_error(error)
