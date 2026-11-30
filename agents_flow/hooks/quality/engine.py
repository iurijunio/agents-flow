"""Quality gate engine: the one entry that the hook, `scan` and pre-commit call.

New files get every rule. A legacy file (in the baseline tree) is compared with its `HEAD`
version and only blocks when it got worse. `[quality] enabled = false` gives a clean result.
"""

from agents_flow.formats.manifest_view import read_manifest_view
from agents_flow.hooks.quality.checker import check_text
from agents_flow.hooks.quality.content import LegacyTrees, current_text, legacy_trees, old_text
from agents_flow.hooks.quality.git_reads import ignored
from agents_flow.hooks.quality.model import CheckRequest, Finding, QualityResult, Source
from agents_flow.hooks.quality.no_worse import worse_findings
from agents_flow.hooks.quality.scope import checked_paths

__all__ = ["CheckRequest", "Finding", "QualityResult", "Source", "check_files"]


def file_findings(request: CheckRequest, trees: LegacyTrees, path: str) -> list[Finding]:
    """Findings of one file: all of them when new, only what got worse when legacy."""
    text = current_text(request.root, path, request.source)
    if text is None:
        return []
    found = check_text(path, text, request.limits)
    old = old_text(request.root, trees, path) if found else None
    return found if old is None else worse_findings(found, check_text(path, old, request.limits))


def paths_to_check(request: CheckRequest, kit_files: frozenset[str]) -> list[str]:
    """Requested code paths without skipped, kit-written and git-ignored ones."""
    paths = checked_paths(request.paths, request.contract_paths, kit_files)
    excluded = ignored(request.root, paths)
    return [path for path in paths if path not in excluded]


def check_files(request: CheckRequest) -> QualityResult:
    """Check the requested files and return every blocking finding, in path and line order."""
    if not request.limits.enabled:
        return QualityResult()
    view = read_manifest_view(request.root)
    paths = paths_to_check(request, view.kit_files)
    if not paths:
        return QualityResult()
    trees = legacy_trees(request.root, view.quality_baseline)
    found = [finding for path in paths for finding in file_findings(request, trees, path)]
    return QualityResult(tuple(sorted(found, key=lambda item: (item.path, item.line, item.rule))))
