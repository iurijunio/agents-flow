"""Command line: render a kit's agents, skills and path rules into a project, or dev-install the kit."""

import argparse
import sys
from pathlib import Path

from agents_flow.definitions.loader import load_kit
from agents_flow.definitions.path_rule_loader import load_path_rules
from agents_flow.definitions.skill_loader import load_skills
from agents_flow.formats.definition_error import DefinitionError
from agents_flow.install.dev_install import DevInstall, default_python, dev_install_files, is_inside_source
from agents_flow.install.instructions import InstructionsError, skip_notice
from agents_flow.install.tool_config.json_files import ConfigFileError
from agents_flow.install.writer import write_files
from agents_flow.permissions.rules import RulesError
from agents_flow.render.rendered import RenderedFile
from agents_flow.render.targets import RENDERERS, render_all, render_rules, render_skills

EXIT_INVALID = 1


def parse_tools(text: str) -> tuple[str, ...]:
    """Split a comma list of tool names. Reject unknown names."""
    tools = tuple(dict.fromkeys(name.strip() for name in text.split(",") if name.strip()))
    unknown = [name for name in tools if name not in RENDERERS]
    if unknown or not tools:
        raise argparse.ArgumentTypeError(f"choose from {', '.join(RENDERERS)}; got '{text}'")
    return tools


def build_parser() -> argparse.ArgumentParser:
    """Arguments: --kit, --target, --tools, --dev-install, --python."""
    parser = argparse.ArgumentParser(description="Render agents-flow agents and skills.")
    parser.add_argument(
        "--kit", type=Path, required=True, help="kit folder (agents/, partials/, skills/, rules/)"
    )
    parser.add_argument("--target", type=Path, required=True, help="project folder to write into")
    parser.add_argument(
        "--tools",
        type=parse_tools,
        default=tuple(RENDERERS),
        help=f"comma list of tools (default: {','.join(RENDERERS)})",
    )
    parser.add_argument(
        "--dev-install",
        action="store_true",
        help="also write permission rules, hook configs and vendored hooks (scratch projects only)",
    )
    parser.add_argument(
        "--python",
        default=default_python(),
        help=f"Python command the hooks run (default: {default_python()})",
    )
    return parser


def report(title: str, issues: list[str]) -> int:
    """Print the problems to stderr and return the invalid exit code."""
    print("\n".join([title, *(f"- {issue}" for issue in issues)]), file=sys.stderr)
    return EXIT_INVALID


def kit_files(kit: Path, tools: tuple[str, ...]) -> list[RenderedFile]:
    """Rendered agents, skills and path rules. Raise one DefinitionError with every issue."""
    files, issues = [], []
    steps = ((load_kit, render_all), (load_skills, render_skills), (load_path_rules, render_rules))
    for load, render in steps:
        try:
            files += render(load(kit), tools)
        except DefinitionError as error:
            issues += error.issues
    if issues:
        raise DefinitionError(issues)
    return files


def install_files(args: argparse.Namespace) -> list[RenderedFile]:
    """Dev install files. Raise RulesError, ConfigFileError or InstructionsError on bad input."""
    return dev_install_files(DevInstall(args.kit, args.target, args.tools, args.python))


def main(argv: list[str] | None = None) -> int:
    """Run the command. Return 0 on success, 1 on invalid input."""
    args = build_parser().parse_args(argv)
    if args.dev_install and is_inside_source(args.target):
        return report("Dev install refused:", [f"{args.target} is inside the agents-flow repository"])
    try:
        files = kit_files(args.kit, args.tools)
    except DefinitionError as error:
        return report("Invalid kit definitions:", list(error.issues))
    notice = None
    if args.dev_install:
        notice = skip_notice(args.target)
        try:
            files += install_files(args)
        except (RulesError, ConfigFileError, InstructionsError) as error:
            return report("Dev install failed:", [str(error)])
    written = write_files(args.target, files)
    print("\n".join(filter(None, [notice, f"Rendered {len(written)} files into {args.target}"])))
    return 0
