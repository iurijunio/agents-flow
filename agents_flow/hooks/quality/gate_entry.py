"""Run the quality gate for a hook or a command: build the request from the config, give the report."""

from collections.abc import Iterable
from pathlib import Path

from agents_flow.config.model import Config
from agents_flow.hooks.quality.engine import CheckRequest, Source, check_files
from agents_flow.hooks.quality.report import format_report
from agents_flow.hooks.quality.scope import is_code_path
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


def changed_code_paths(root: Path) -> tuple[str, ...]:
    """Changed and untracked code files, relative to the root, in a stable order."""
    return tuple(sorted(path for path in changed_files(root) if is_code_path(path)))
