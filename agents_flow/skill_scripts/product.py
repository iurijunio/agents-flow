"""`product` skill script: read and edit the feature backlog of `docs/product.md`.

Commands: features, set, check. See `build_parser` for the arguments.
"""

import argparse
from pathlib import Path

from agents_flow.config.paths import PRODUCT_DOC, WORK_FOLDER, active_work_files
from agents_flow.formats import product_format
from agents_flow.skill_scripts.common import doc_files
from agents_flow.skill_scripts.common.errors import UsageError
from agents_flow.skill_scripts.common.script_io import (
    EXIT_OK,
    OK,
    emit,
    parse_args,
    report,
    usage_error,
)

PRODUCT = PRODUCT_DOC.as_posix()


def feature_id(value: str) -> str:
    """argparse type for `F<n>`."""
    if not product_format.FEATURE_ID.fullmatch(value):
        raise argparse.ArgumentTypeError(f"'{value}' is not a feature id like F2")
    return value


def product_lines(root: Path) -> list[str]:
    """The lines of `docs/product.md`; UsageError when it is missing."""
    path = root / PRODUCT_DOC
    if not path.is_file():
        raise UsageError(f"{PRODUCT} is missing (run the prd skill)")
    return doc_files.read_lines(path)


def list_features(args: argparse.Namespace, root: Path) -> int:
    """Print one line per feature: id, status, name, work file."""
    found = product_format.features(product_lines(root))
    lines = [f"{item.id} {item.status} — {item.name} — work: {item.work}" for item in found]
    emit(lines or [f"No features in {PRODUCT}."])
    return EXIT_OK


def set_feature(args: argparse.Namespace, root: Path) -> int:
    """Set a feature's status and work file; a fault when an active feature has no work file."""
    lines = product_lines(root)
    work = Path(args.work).name if args.work else None
    try:
        new = product_format.with_feature(lines, args.feature, args.status, work)
    except LookupError as error:
        raise UsageError(str(error)) from error
    feature = next(item for item in product_format.features(new) if item.id == args.feature)
    if feature.status == "active" and feature.work == product_format.NO_WORK:
        return report([f"{PRODUCT}: {feature.id} active needs --work <file in {WORK_FOLDER.as_posix()}/>."])
    if new != lines:
        doc_files.write_lines(root, root / PRODUCT_DOC, new)
    emit([OK])
    return EXIT_OK


def check(args: argparse.Namespace, root: Path) -> int:
    """Print the format faults of the product document."""
    work_names = {path.name for path in active_work_files(root)}
    faults = product_format.product_faults(product_lines(root), work_names, WORK_FOLDER.as_posix())
    return report([f"{PRODUCT}: {fault}" for fault in faults])


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="product.py", description=f"Read and edit the {PRODUCT} backlog.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("features", help="list the features").set_defaults(run=list_features)
    commands.add_parser("check", help="check the prd format").set_defaults(run=check)
    setting = commands.add_parser("set", help="set a feature's status and work file")
    setting.add_argument("feature", type=feature_id)
    setting.add_argument("status", choices=product_format.STATUSES)
    setting.add_argument("--work", metavar="FILE", help=f"work file name in {WORK_FOLDER.as_posix()}/")
    setting.set_defaults(run=set_feature)
    return parser


def main(argv: list[str], root: Path) -> int:
    """Run one command; exit 0 pass, 1 fault, 2 usage error."""
    args = parse_args(build_parser(), argv)
    if isinstance(args, int):
        return args
    try:
        return args.run(args, root)
    except UsageError as error:
        return usage_error(error)
