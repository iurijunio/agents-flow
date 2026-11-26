"""Fixed caps and line patterns of the output filter and the search cap.

The line caps that start filtering live in the config (`filter_line_cap`, `search_line_cap`).
"""

import re

KEPT_LINE_CAP = 40
SUMMARY_LINE_COUNT = 5
LOG_FOLDER = "logs"

IMPORTANT_LINE = re.compile(
    r"\b(?:error|errors|exception|traceback|fail|failed|failure|failures|fatal|panic|denied)\b"
    r"|^E\s"
    r"|^\s*File \".+\", line \d+"
    r"|Error:",
    re.IGNORECASE,
)
SEARCH_COMMAND = re.compile(
    r"^\s*(?:cd\s+\S+\s*(?:&&|;)\s*)?"
    r"(?:rg|grep|egrep|fgrep|ag|ack|fd|find|git\s+grep|git\s+ls-files|Select-String|Get-ChildItem)\b",
    re.IGNORECASE,
)


def is_important(line: str) -> bool:
    """True for a line that shows an error, a failure or a traceback frame."""
    return bool(IMPORTANT_LINE.search(line))


def is_search_command(command: str) -> bool:
    """True when the shell command is a search whose output is a list of matches."""
    return bool(SEARCH_COMMAND.match(command))
