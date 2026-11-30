"""`file-lines`: a code file, in any language, longer than `file_lines`."""

from agents_flow.config.model import QualityConfig
from agents_flow.formats.quality_rules import FILE_LINES
from agents_flow.hooks.quality.model import Finding


def check(path: str, text: str, limits: QualityConfig) -> list[Finding]:
    """One finding at line 1 when the file has more lines than the limit."""
    count = len(text.splitlines())
    if count <= limits.file_lines:
        return []
    return [Finding(path, 1, FILE_LINES, count, limits.file_lines)]
