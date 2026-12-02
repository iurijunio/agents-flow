"""Run the quality gate for a hook or a command: build the request from the config, give the report."""

from collections.abc import Iterable
from pathlib import Path, PurePosixPath

from agents_flow.config.model import Config
from agents_flow.formats.manifest_view import read_manifest_view
from agents_flow.hooks.quality.checker import check_text
from agents_flow.hooks.quality.content import legacy_trees, old_text
from agents_flow.hooks.quality.engine import CheckRequest, Source, check_files
from agents_flow.hooks.quality.git_reads import ignored
from agents_flow.hooks.quality.linters import lint_findings
from agents_flow.hooks.quality.model import Finding, QualityResult
from agents_flow.hooks.quality.no_worse import worse_findings
from agents_flow.hooks.quality.report import format_report
from agents_flow.hooks.quality.scope import checked_paths, is_code_path
from agents_flow.hooks.repo_files import changed_files


def gate_report(root: Path, config: Config, paths: Iterable[str], source: Source = Source.WORKTREE) -> str:
    """Report text for the project-relative `paths`; empty when clean or the gate is off."""
    request = CheckRequest(
        root=root,
        limits=config.quality,
        paths=tuple(paths),
        source=source,
        contract_paths=config.contract_paths,
    )
    return format_report(check_files(request))


def text_findings(root: Path, config: Config, path: str, text: str) -> list[Finding]:
    """Findings of one text: the built-in rules plus the project linter for its extension."""
    found = check_text(path, text, config.quality)
    extension = PurePosixPath(path).suffix.removeprefix(".")
    template = config.lint_stdin_commands.get(extension)
    if template:
        found.extend(lint_findings(path, text, template, root))
    return found


def gate_text(root: Path, config: Config, path: str, text: str) -> str:
    """Report text for the content `text` would leave in `path`; empty when clean or skipped.

    A legacy file is compared with its `HEAD` version, as the on-disk check does.
    """
    if not config.quality.enabled:
        return ""
    view = read_manifest_view(root)
    if not checked_paths((path,), config.contract_paths, view.kit_files):
        return ""
    if ignored(root, (path,)):
        return ""
    found = text_findings(root, config, path, text)
    if found:
        trees = legacy_trees(root, view.quality_baseline)
        old = old_text(root, trees, path)
        found = found if old is None else worse_findings(found, text_findings(root, config, path, old))
    return format_report(QualityResult(tuple(found))) if found else ""


def changed_code_paths(root: Path) -> tuple[str, ...]:
    """Changed and untracked code files, relative to the root, in a stable order."""
    return tuple(sorted(path for path in changed_files(root) if is_code_path(path)))
