"""Command line: render a kit's agent definitions into a target project."""

import argparse
import sys
from pathlib import Path

from agents_flow.definitions.loader import load_kit
from agents_flow.definitions.model import DefinitionError
from agents_flow.install.writer import write_files
from agents_flow.render.targets import RENDERERS, render_all

EXIT_INVALID = 1


def parse_tools(text: str) -> tuple[str, ...]:
    """Split a comma list of tool names. Reject unknown names."""
    tools = tuple(dict.fromkeys(name.strip() for name in text.split(",") if name.strip()))
    unknown = [name for name in tools if name not in RENDERERS]
    if unknown or not tools:
        raise argparse.ArgumentTypeError(f"choose from {', '.join(RENDERERS)}; got '{text}'")
    return tools


def build_parser() -> argparse.ArgumentParser:
    """Arguments: --kit, --target, --tools."""
    parser = argparse.ArgumentParser(description="Render agents-flow agent definitions.")
    parser.add_argument("--kit", type=Path, required=True, help="kit folder with agents/ and partials/")
    parser.add_argument("--target", type=Path, required=True, help="project folder to write into")
    parser.add_argument(
        "--tools",
        type=parse_tools,
        default=tuple(RENDERERS),
        help=f"comma list of tools (default: {','.join(RENDERERS)})",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the command. Return 0 on success, 1 on invalid definitions."""
    args = build_parser().parse_args(argv)
    try:
        definitions = load_kit(args.kit)
    except DefinitionError as error:
        lines = ["Invalid agent definitions:", *(f"- {issue}" for issue in error.issues)]
        print("\n".join(lines), file=sys.stderr)
        return EXIT_INVALID
    written = write_files(args.target, render_all(definitions, args.tools))
    print(f"Rendered {len(written)} files into {args.target}")
    return 0
