"""Argument parsing, exit codes and capped output of the skill scripts.

Output is `OK`, facts, or one fault per line, at most `LINE_CAP` lines. Exit 0 pass, 1 fault,
2 usage error.
"""

import argparse
import io
import sys
from collections.abc import Sequence
from typing import TextIO

from agents_flow.skill_scripts.common.errors import UsageError

EXIT_OK = 0
EXIT_FAULT = 1
EXIT_USAGE = 2
LINE_CAP = 60
OK = "OK"


def parse_args(parser: argparse.ArgumentParser, argv: Sequence[str]) -> argparse.Namespace | int:
    """The parsed arguments, or the exit code when argparse ended the run (`--help`, bad usage)."""
    try:
        return parser.parse_args(list(argv))
    except SystemExit as stop:
        return stop.code if isinstance(stop.code, int) else EXIT_USAGE


def capped(lines: Sequence[str], cap: int = LINE_CAP) -> list[str]:
    """At most `cap` lines; the last one says how many were left out."""
    if len(lines) <= cap:
        return list(lines)
    kept = list(lines[: cap - 1])
    return [*kept, f"... {len(lines) - len(kept)} more lines"]


def utf8(stream: TextIO) -> TextIO:
    """The stream set to UTF-8, so doc text prints the same on every console."""
    if isinstance(stream, io.TextIOWrapper):
        stream.reconfigure(encoding="utf-8", errors="replace")
    return stream


def emit(lines: Sequence[str]) -> None:
    """Print the capped lines to stdout."""
    stream = utf8(sys.stdout)
    for line in capped(lines):
        print(line, file=stream)


def report(faults: Sequence[str]) -> int:
    """Print `OK` or the faults; return the matching exit code."""
    emit(faults or [OK])
    return EXIT_FAULT if faults else EXIT_OK


def usage_error(error: UsageError) -> int:
    """Print the usage error to stderr and return the usage exit code."""
    print(f"error: {error}", file=utf8(sys.stderr))
    return EXIT_USAGE
