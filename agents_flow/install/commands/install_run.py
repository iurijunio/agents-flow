"""Run `install` or `update`: plan, print, stop on dirty files, ask, apply, report."""

from agents_flow.install.commands import texts
from agents_flow.install.commands.apply_step import Output, check_dirty, confirm_and_apply
from agents_flow.install.commands.detect import Which, detect_tools, python_problem
from agents_flow.install.commands.gather import CODEX_HOOKS
from agents_flow.install.commands.install import Answers, Session, planned
from agents_flow.install.commands.options import Prompter, RunOptions, RunStoppedError
from agents_flow.install.commands.plan_text import plan_lines
from agents_flow.install.dev_install import package_folder
from agents_flow.install.git_state import clone_version
from agents_flow.install.instructions import AGENTS_FILE
from agents_flow.install.manifest import Install
from agents_flow.install.merge.agents_md import text_size_warning
from agents_flow.install.plan.actions import CONFLICT, KIT_TAKEN, Plan
from agents_flow.permissions.rules import KIT_RULES, read_permissions
from agents_flow.render.targets import RENDERERS, parse_tools


def choose_tools(options: RunOptions, prompter: Prompter, which: Which) -> tuple[str, ...]:
    """`--tools`, else the detected tools, else ask. Raise RunStoppedError when none is chosen."""
    tools = options.tools or detect_tools(options.target, which)
    if tools:
        return tools
    names = ",".join(RENDERERS)
    answer = prompter.text(texts.ASK_TOOLS.format(tools=names), "")
    try:
        return parse_tools(answer)
    except ValueError as error:
        raise RunStoppedError(texts.STOP_NO_TOOL.format(tools=names)) from error


def start(options: RunOptions, prompter: Prompter, which: Which) -> Session:
    """Check Python, choose the tools and read the kit version. Raise RunStoppedError."""
    if problem := python_problem():
        raise RunStoppedError(problem)
    tools = choose_tools(options, prompter, which)
    return Session(options, prompter, Install(clone_version(package_folder().parent), tools, options.python))


def notes(options: RunOptions, plan: Plan, answers: Answers) -> list[str]:
    """Warnings and reports printed under the plan."""
    warnings = list(answers.warnings)
    if answers.codex_hooks_tracked:
        warnings.append(texts.CODEX_HOOKS_TRACKED.format(path=CODEX_HOOKS))
    agents = next((a.after for a in plan.actions if a.path == str(AGENTS_FILE) and a.after), None)
    warnings += filter(None, [text_size_warning(agents)])
    lines = [texts.WARNING.format(text=text) for text in warnings]
    lines += [texts.OFFER_DECLINED.format(label=offer.label()) for offer in answers.declined]
    reasons = {rule.id: rule.reason for rule in read_permissions(options.kit / KIT_RULES).rules}
    off = answers.config.permissions.off
    lines += [texts.RULE_OFF.format(id=item, reason=reasons.get(item, "")) for item in off]
    kept = [a for a in plan.of_kind(CONFLICT) if a.pointer and a.note != KIT_TAKEN]
    return lines + [texts.CONFLICT_KEPT.format(path=a.path, pointer=a.pointer) for a in kept]


def run_install(options: RunOptions, prompter: Prompter, out: Output, which: Which) -> int:
    """Install or update the kit in the target. Raise RunStoppedError or a format error."""
    plan, answers = planned(start(options, prompter, which))
    for line in [*plan_lines(plan), *notes(options, plan, answers), *check_dirty(options, plan)]:
        out(line)
    return confirm_and_apply(options, prompter, out, plan)
