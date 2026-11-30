"""Legacy compare: a legacy file may keep its old findings but must not get worse.

Findings match by rule and symbol (qualified function name, imported name; empty for file-level
rules). A group that is new, has more findings, or has a larger measure than the old version
blocks: all its current findings are reported.
"""

from collections import defaultdict
from collections.abc import Iterable

from agents_flow.hooks.quality.model import Finding

GroupKey = tuple[str, str]


def grouped(findings: Iterable[Finding]) -> dict[GroupKey, list[Finding]]:
    """Findings by (rule, symbol)."""
    groups: dict[GroupKey, list[Finding]] = defaultdict(list)
    for finding in findings:
        groups[(finding.rule, finding.symbol)].append(finding)
    return groups


def is_worse(current: list[Finding], old: list[Finding]) -> bool:
    """True when the group is new, grew in count, or its largest measure grew."""
    if not old:
        return True
    largest = max(finding.measure for finding in current)
    return len(current) > len(old) or largest > max(finding.measure for finding in old)


def worse_findings(current: Iterable[Finding], old: Iterable[Finding]) -> list[Finding]:
    """Current findings of the groups that got worse than in the old version."""
    old_groups = grouped(old)
    return [
        finding
        for key, group in grouped(current).items()
        if is_worse(group, old_groups.get(key, []))
        for finding in group
    ]
