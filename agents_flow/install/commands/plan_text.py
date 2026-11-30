"""Print a plan: one line per action with its tool, short diffs for changes, conflicts, snippets."""

from agents_flow.install.commands import texts
from agents_flow.install.commands.tool_paths import tool_label
from agents_flow.install.plan.actions import CHANGE, CONFLICT, MANUAL, REMOVE_BY_HAND, SKIP, Action, Plan


def action_line(action: Action) -> str:
    """`<kind> <path> [<tool>]`, with the conflict key and the note."""
    key = ""
    if action.pointer:
        key = texts.CONFLICT_KEY.format(pointer=action.pointer, user=action.before, kit=action.after)
    note = f" - {texts.NOTES[action.note]}" if action.note in texts.NOTES else ""
    tool = tool_label(action.path)
    return texts.ACTION_LINE.format(kind=action.kind, path=action.path, key=key, tool=tool, note=note)


def action_lines(action: Action, with_diff: bool) -> list[str]:
    """The line of one action, then its diff or snippet when asked."""
    lines = [action_line(action)]
    if action.kind == MANUAL:
        head = texts.MANUAL_REMOVE_HEAD if action.note == REMOVE_BY_HAND else texts.MANUAL_HEAD
        lines += [head, *(f"    {line}" for line in action.detail.splitlines())]
    elif with_diff and action.kind in (CHANGE, CONFLICT) and action.diff and not action.pointer:
        lines += [f"    {line}" for line in action.diff.splitlines()]
    return lines


def plan_lines(plan: Plan, with_diff: bool = True) -> list[str]:
    """Every action except skips, then a count line."""
    shown = [action for action in plan.actions if action.kind != SKIP]
    lines = [line for action in shown for line in action_lines(action, with_diff)]
    counts: dict[str, int] = {}
    for action in shown:
        counts[action.kind] = counts.get(action.kind, 0) + 1
    summary = ", ".join(f"{count} {kind}" for kind, count in counts.items()) or texts.NOTHING_TO_DO
    return [*lines, texts.PLAN_SUMMARY.format(summary=summary)]
