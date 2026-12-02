"""`work` skill script: read and edit the active work file in `docs/work/`.

Commands: status, mark, park, unpark, check, new, close. See `build_parser` for the arguments.
"""

import argparse
from collections.abc import Callable
from datetime import date
from pathlib import Path

from agents_flow.config.paths import HISTORY_DOC, WORK_FOLDER, active_work_files
from agents_flow.formats.work_file import (
    DONE_TASK,
    is_autonomous,
    open_tasks,
    parked_tasks,
    tasks_with,
)
from agents_flow.formats.work_format import work_file_faults
from agents_flow.hooks.text_lists import short_list
from agents_flow.skill_scripts import work_lifecycle, work_tasks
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

TASK_TEXT_CAP = 100
PARKED_TEXT_CAP = 60


def today() -> str:
    """Today's date for ledger and history lines."""
    return date.today().isoformat()


def task_id(value: str) -> str:
    """argparse type for `T<n>`."""
    if not work_tasks.TASK_ID.fullmatch(value):
        raise argparse.ArgumentTypeError(f"'{value}' is not a task id like T2")
    return value


def work_path(root: Path, name: str | None) -> Path:
    """The chosen work file: `--file`, else the only active one; UsageError otherwise."""
    if name:
        path = root / WORK_FOLDER / Path(name).name
        if not path.is_file():
            raise UsageError(f"no work file {WORK_FOLDER.as_posix()}/{Path(name).name}")
        return path
    found = active_work_files(root)
    if len(found) != 1:
        names = short_list([path.name for path in found])
        raise UsageError(f"{len(found)} work files in {WORK_FOLDER.as_posix()} ({names}); pass --file")
    return found[0]


def rel(root: Path, path: Path) -> str:
    """Project-relative path with forward slashes."""
    return doc_files.relative_doc(root, path).as_posix()


def status(args: argparse.Namespace, root: Path) -> int:
    """Print mode, next open task and parked tasks in at most 6 lines."""
    if not args.file and not active_work_files(root):
        emit([f"No active work file in {WORK_FOLDER.as_posix()}/."])
        return EXIT_OK
    path = work_path(root, args.file)
    lines = doc_files.read_lines(path)
    waiting, held = open_tasks(lines), parked_tasks(lines)
    emit(
        [
            f"Work file: {rel(root, path)}",
            f"Mode: {'autonomous' if is_autonomous(lines) else 'interactive'}",
            f"Next task: {waiting[0][:TASK_TEXT_CAP] if waiting else 'none'}",
            f"Parked: {short_list([task[:PARKED_TEXT_CAP] for task in held])}",
            f"Tasks: {len(tasks_with(lines, DONE_TASK))} done, {len(waiting)} open, {len(held)} parked",
        ]
    )
    return EXIT_OK


Lines = list[str]


def no_notes(lines: Lines) -> Lines:
    return []


def edit(
    args: argparse.Namespace,
    root: Path,
    change: Callable[[Lines], Lines],
    notes: Callable[[Lines], Lines] = no_notes,
) -> int:
    """Apply `change` and the optional ledger line, write only when something changed; print OK
    and the `notes` of the lines before the change."""
    path = work_path(root, args.file)
    lines = doc_files.read_lines(path)
    new = change(lines)
    if args.ledger:
        new = work_tasks.with_ledger_line(new, f"{today()} {' '.join(args.ledger.split())}")
    if new != lines:
        doc_files.write_lines(root, path, new)
    emit([OK, *notes(lines)])
    return EXIT_OK


def missing_listed(args: argparse.Namespace, root: Path) -> list[str]:
    """Faults for the task's listed files that do not exist, when it is marked done."""
    if args.state != "done" or args.missing_ok:
        return []
    lines = doc_files.read_lines(work_path(root, args.file))
    missing = [path for path in work_tasks.listed_paths(lines, args.task) if not (root / path).exists()]
    return [
        f"{args.task}: listed file {path} is missing (build it, fix the task, or pass --missing-ok)."
        for path in missing
    ]


def mark(args: argparse.Namespace, root: Path) -> int:
    if faults := missing_listed(args, root):
        return report(faults)
    return edit(
        args,
        root,
        lambda lines: work_tasks.marked(lines, args.task, args.state),
        lambda lines: work_tasks.order_notes(lines, args.task, args.state),
    )


def park(args: argparse.Namespace, root: Path) -> int:
    reason = " ".join(args.reason)
    return edit(args, root, lambda lines: work_tasks.parked(lines, args.task, reason))


def unpark(args: argparse.Namespace, root: Path) -> int:
    return edit(args, root, lambda lines: work_tasks.unparked(lines, args.task))


def check(args: argparse.Namespace, root: Path) -> int:
    """Print the format faults of the work file, each with its path."""
    path = work_path(root, args.file)
    faults = work_file_faults(doc_files.read_lines(path))
    return report([f"{rel(root, path)}: {fault}" for fault in faults])


def new(args: argparse.Namespace, root: Path) -> int:
    """Write a skeleton work file; a fault when the file exists."""
    path = root / WORK_FOLDER / work_lifecycle.work_file_name(args.id, args.slug)
    if path.exists():
        return report([f"{rel(root, path)} exists (edit it, or choose another id or slug)."])
    doc_files.write_lines(root, path, work_lifecycle.skeleton(args.id, args.slug, today()))
    emit([f"OK {rel(root, path)}"])
    return EXIT_OK


def close(args: argparse.Namespace, root: Path) -> int:
    """Add the history line and delete the work file; refuse while a task is open or parked."""
    path = work_path(root, args.file)
    lines = doc_files.read_lines(path)
    if faults := work_lifecycle.close_faults(lines):
        return report(faults)
    history_path = root / HISTORY_DOC
    line = work_lifecycle.history_line(lines, today(), path.name, args.summary)
    history = doc_files.read_lines(history_path)
    doc_files.write_lines(root, history_path, work_lifecycle.with_history_line(history, line, path.name))
    doc_files.delete_doc(root, path)
    emit([OK])
    return EXIT_OK


def add_ledger(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--ledger", metavar="TEXT", help="also add a dated ledger line (once)")


def add_commands(parser: argparse.ArgumentParser) -> None:
    """Register every command with its arguments and handler."""
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("status", help="mode, next task, parked tasks").set_defaults(run=status)
    commands.add_parser("check", help="check the D3 format").set_defaults(run=check)
    marking = commands.add_parser("mark", help="set a task done or open")
    marking.add_argument("task", type=task_id)
    marking.add_argument("state", choices=sorted(work_tasks.STATE_MARKERS))
    marking.add_argument(
        "--missing-ok", action="store_true", help="mark done although a listed file is missing"
    )
    add_ledger(marking)
    marking.set_defaults(run=mark)
    parking = commands.add_parser("park", help="park a task with a reason")
    parking.add_argument("task", type=task_id)
    parking.add_argument("reason", nargs="+")
    add_ledger(parking)
    parking.set_defaults(run=park)
    unparking = commands.add_parser("unpark", help="set a parked task open")
    unparking.add_argument("task", type=task_id)
    add_ledger(unparking)
    unparking.set_defaults(run=unpark)
    creating = commands.add_parser("new", help=f"write a skeleton {WORK_FOLDER.as_posix()}/<id>-<slug>.md")
    creating.add_argument("id")
    creating.add_argument("slug")
    creating.set_defaults(run=new)
    closing = commands.add_parser("close", help="history line, then delete the finished work file")
    closing.add_argument("--summary", metavar="TEXT", help="result for the history line (default: goal)")
    closing.set_defaults(run=close)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="work.py", description="Read and edit the active work file.")
    parser.add_argument(
        "--file", metavar="NAME", help=f"work file name in {WORK_FOLDER.as_posix()}/ (default: the only one)"
    )
    add_commands(parser)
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
