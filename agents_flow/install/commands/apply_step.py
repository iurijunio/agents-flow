"""The shared last steps of install, update and uninstall: the git check, then ask and apply."""

from collections.abc import Callable

from agents_flow.install.commands import texts
from agents_flow.install.commands.git_state import dirty_paths, is_git_repo
from agents_flow.install.commands.options import Prompter, RunOptions, RunStoppedError
from agents_flow.install.plan.actions import Plan
from agents_flow.install.plan.apply import apply_plan

EXIT_OK = 0
Output = Callable[[str], None]


def check_dirty(options: RunOptions, plan: Plan) -> list[str]:
    """Lines about uncommitted files the plan changes. Raise RunStoppedError unless dry run or force."""
    target = options.target
    if not is_git_repo(target):
        return [texts.WARNING.format(text=texts.NOT_A_REPO)]
    if options.force:
        return []
    dirty = dirty_paths(target, [action.path for action in plan.actions if action.writes and action.before])
    if dirty is None:
        raise RunStoppedError(texts.STOP_GIT_FAILED.format(target=target))
    if not dirty:
        return []
    message = texts.STOP_DIRTY.format(paths=", ".join(dirty))
    if options.dry_run:
        return [texts.WARNING.format(text=message)]
    raise RunStoppedError(message)


def confirm_and_apply(options: RunOptions, prompter: Prompter, out: Output, plan: Plan) -> int:
    """Apply the plan unless it is a dry run, writes nothing, or the user says no."""
    if options.dry_run or not plan.writes_anything:
        return EXIT_OK
    if not options.yes and not prompter.confirm(texts.ASK_APPLY, False):
        out(texts.NOTHING_WRITTEN)
        return EXIT_OK
    written = apply_plan(options.target, plan)
    out(texts.APPLIED.format(count=len(written), target=options.target))
    return EXIT_OK
