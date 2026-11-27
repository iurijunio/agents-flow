"""Fixed caps and line patterns of the output filter and the search cap.

The line caps that start filtering live in the config (`filter_line_cap`, `search_line_cap`).
A shell file read (`cat`, `Get-Content`, `head`, `sed -n`, ..., optionally piped into a slicer such
as `Select-Object`) is not command output: it passes up to READ_LINE_CAP lines. Codex has no read
tool, so its file reads go through the shell.
"""

import re

from agents_flow.hooks.shell_words import pipelines, program_name

KEPT_LINE_CAP = 40
SUMMARY_LINE_COUNT = 5
LOG_FOLDER = "logs"
READ_LINE_CAP = 500
FILE_READERS = frozenset({"cat", "type", "get-content", "gc", "head", "tail", "more", "nl"})
LINE_PRINT_FLAG = "-n"
SLICERS = frozenset({"select-object", "select", "head", "tail"})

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


def is_reader(stage: list[str]) -> bool:
    """True for a stage that prints a file: a reader program, or `sed -n` with a line range."""
    if not stage[1:]:
        return False
    name = program_name(stage[0])
    return name in FILE_READERS or (name == "sed" and LINE_PRINT_FLAG in stage[1:])


def is_file_read(command: str) -> bool:
    """True when every pipeline starts with a file reader and pipes only into slicers."""
    found = pipelines(command)
    return bool(found) and all(
        is_reader(pipeline[0]) and all(program_name(stage[0]) in SLICERS for stage in pipeline[1:])
        for pipeline in found
    )
