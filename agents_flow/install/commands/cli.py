"""Command line of the installer: `install`, `update`, `uninstall` and `status`."""

import argparse
import shutil
import sys
from pathlib import Path

from agents_flow.config.model import ConfigError
from agents_flow.formats.definition_error import DefinitionError
from agents_flow.install.commands import texts
from agents_flow.install.commands.install_run import run_install
from agents_flow.install.commands.options import RunOptions, RunStoppedError, prompter_for
from agents_flow.install.commands.status import run_status
from agents_flow.install.commands.uninstall import run_uninstall
from agents_flow.install.dev_install import default_python, is_inside_source, package_folder
from agents_flow.install.instructions import InstructionsError
from agents_flow.install.manifest import ManifestError
from agents_flow.install.merge.result import MergeError
from agents_flow.install.writer import ProjectFileError
from agents_flow.permissions.rules import RulesError
from agents_flow.render.targets import parse_tools

COMMANDS = ("install", "update", "uninstall", "status")
EXIT_STOP = 1
STOP_ERRORS = (
    RunStoppedError,
    ConfigError,
    DefinitionError,
    InstructionsError,
    ManifestError,
    MergeError,
    RulesError,
    ProjectFileError,
)


def build_parser() -> argparse.ArgumentParser:
    """Arguments: command, --target, --kit, --tools, --python, --dry-run, --yes, --force."""
    parser = argparse.ArgumentParser(prog="agents_flow.py", description="Install the agents-flow kit.")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("--target", type=Path, required=True, help="project folder")
    parser.add_argument("--kit", type=Path, default=package_folder().parent / "kit", help="kit folder")
    parser.add_argument("--tools", type=parse_tools, default=None, help="tools (default: detect)")
    parser.add_argument("--python", default=default_python(), help="Python command for hooks and launchers")
    parser.add_argument("--dry-run", action="store_true", help="print the plan and write nothing")
    parser.add_argument("--yes", action="store_true", help="apply without asking; keep every default")
    parser.add_argument("--force", action="store_true", help="go on when files have uncommitted changes")
    return parser


def options_of(args: argparse.Namespace) -> RunOptions:
    """Run options from parsed arguments."""
    target = args.target.resolve()
    return RunOptions(args.kit, target, args.tools, args.python, args.dry_run, args.yes, args.force)


def dispatch(command: str, options: RunOptions) -> int:
    """Run one command and return its exit code."""
    if command == "status":
        return run_status(options, print)
    if command == "uninstall":
        return run_uninstall(options, prompter_for(options), print)
    return run_install(options, prompter_for(options), print, shutil.which)


def safe_console() -> None:
    """Print any character on a console whose code page lacks it (Windows cp1252) as an escape."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(errors="backslashreplace")


def main(argv: list[str] | None = None) -> int:
    """Parse, refuse this repository as a target, run, and report a stop on stderr."""
    safe_console()
    args = build_parser().parse_args(argv)
    options = options_of(args)
    if is_inside_source(options.target):
        print(texts.REFUSED.format(target=options.target), file=sys.stderr)
        return EXIT_STOP
    try:
        return dispatch(args.command, options)
    except STOP_ERRORS as error:
        print(texts.STOPPED.format(error=error), file=sys.stderr)
        return EXIT_STOP
