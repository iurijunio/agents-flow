"""Values the quality gate passes around: the request, one finding and the result."""

from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from agents_flow.config.model import QualityConfig


class Source(Enum):
    """Where the checked content comes from: the files on disk or the git index."""

    WORKTREE = "worktree"
    STAGED = "staged"


@dataclass(frozen=True)
class CheckRequest:
    """Files to check. `paths` are project-relative with forward slashes; skipped paths are dropped.

    `contract_paths` is the project config list of the same name: those paths are skipped too.
    """

    root: Path
    limits: QualityConfig
    paths: tuple[str, ...]
    source: Source = Source.WORKTREE
    contract_paths: tuple[str, ...] = ()


@dataclass(frozen=True)
class Finding:
    """One broken rule. `measure` and `limit` are lines or parameters (0 for yes/no rules).

    `symbol` names what the finding is about (qualified function name, imported name; empty for
    file-level rules); the legacy compare matches findings by rule and symbol.
    """

    path: str
    line: int
    rule: str
    measure: int
    limit: int
    symbol: str = ""


@dataclass(frozen=True)
class QualityResult:
    """Every finding of one check, in path and line order."""

    findings: tuple[Finding, ...] = ()
