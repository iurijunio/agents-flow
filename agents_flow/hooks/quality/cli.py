"""Quality gate command: `scan <paths>` checks files on disk, `pre-commit` checks the staged files.

Exit 0 clean, 1 findings, 2 usage or config error. The report goes to stdout for `scan` and to
stderr for `pre-commit`, where git shows it.
"""

import argparse
import logging
import sys
from pathlib import Path

from agents_flow.config.model import ConfigError
from agents_flow.config.paths import find_project_root
from agents_flow.config.store import read_config
from agents_flow.hooks.project_paths import relative
from agents_flow.hooks.quality.engine import Source
from agents_flow.hooks.quality.gate_entry import gate_report
from agents_flow.hooks.repo_files import git_entries

EXIT_CLEAN = 0
EXIT_FINDINGS = 1
EXIT_USAGE = 2
SCAN = "scan"
PRE_COMMIT = "pre-commit"
STAGED_ARGS = ("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")


def build_parser() -> argparse.ArgumentParser:
    """Two commands: `scan <paths>` and `pre-commit`."""
    parser = argparse.ArgumentParser(prog="quality.py", description="agents-flow quality gate.")
    commands = parser.add_subparsers(dest="command", required=True)
    scan = commands.add_parser(SCAN, help="check files on disk")
    scan.add_argument("paths", nargs="+", type=Path, help="files to check")
    commands.add_parser(PRE_COMMIT, help="check the staged content of the staged files")
    return parser


def run(command: str, paths: list[Path], root: Path) -> int:
    """Check the files of one command; print the report; return the exit code."""
    config = read_config(root)
    if command == SCAN:
        report = gate_report(root, config, [relative(str(path), Path.cwd(), root) for path in paths])
        stream = sys.stdout
    else:
        report = gate_report(root, config, git_entries(root, *STAGED_ARGS), Source.STAGED)
        stream = sys.stderr
    if not report:
        return EXIT_CLEAN
    print(report, file=stream)
    return EXIT_FINDINGS


def main(argv: list[str] | None = None) -> int:
    """Parse the arguments and run the command from the project that holds the current folder."""
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    args = build_parser().parse_args(argv)
    root = find_project_root(Path.cwd())
    try:
        return run(args.command, list(getattr(args, "paths", [])), root)
    except ConfigError as error:
        print(f"agents-flow: bad config: {error}", file=sys.stderr)
        return EXIT_USAGE
