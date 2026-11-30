"""Gate report: at most 20 findings, one per line, then the total and how to turn a rule off."""

from agents_flow.config.paths import CONFIG_FILE, DATA_FOLDER
from agents_flow.formats.quality_rules import MEASURED_RULES
from agents_flow.hooks.quality.model import Finding, QualityResult

MAX_LINES = 20
HEADER = "Quality gate: fix these before moving on."
OFF_HINT = f'Turn a rule off: [quality] off = ["<id>"] in {DATA_FOLDER}/{CONFIG_FILE}'


def finding_line(finding: Finding) -> str:
    """`path:line rule (measure > limit) symbol`, or `path:line rule symbol` for yes/no rules."""
    head = f"{finding.path}:{finding.line} {finding.rule}"
    if finding.rule in MEASURED_RULES:
        head += f" ({finding.measure} > {finding.limit})"
    return f"{head} {finding.symbol}" if finding.symbol else head


def format_report(result: QualityResult) -> str:
    """The report text; empty when there is no finding."""
    findings = result.findings
    if not findings:
        return ""
    lines = [HEADER, *(finding_line(finding) for finding in findings[:MAX_LINES])]
    if len(findings) > MAX_LINES:
        lines.append(f"... {len(findings) - MAX_LINES} more, {len(findings)} in total")
    lines.append(OFF_HINT)
    return "\n".join(lines)
