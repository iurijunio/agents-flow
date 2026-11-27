"""Path rules: inject the rules and constitution articles that cover the files a call touches.

- Codex: PreToolUse of an `apply_patch` edit gets path rules and articles as context.
- OpenCode: PostToolUse of `read` and `edit` appends path rules (and, on edits, articles) to the
  result; its PreToolUse cannot inject.
- Claude loads path rules natively (`.claude/rules/`), so its edits get articles only.
Each rule or article is injected once per session. The injected list resets when the context is
compacted (SessionStart with source `compact`, or PreCompact for a tool without that source).
One injection holds at most MAX_LINES lines; what does not fit comes with the next matching call.
The injected keys are saved through `Decision.remember`, so a call that a guard blocks, or a tool
that cannot inject, leaves them for the next call. The text has no date, time or changing number
(D6).
"""

from agents_flow.definitions.path_rule_fields import MAX_BODY_LINES
from agents_flow.hooks.context.rule_sources import Snippet, article_snippets, rule_snippets
from agents_flow.hooks.events import CLAUDE, OPENCODE, Decision, EventKind, HookEvent, ToolCall, ToolKind
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.project_paths import relative
from agents_flow.hooks.state import SessionState

INJECTED_KEY = "path_rules_injected"
"""State key: keys of the rules and articles injected since the last compaction (list of str)."""
MAX_LINES = MAX_BODY_LINES + 1
"""A whole rule (its title line and the longest body the rule format allows) always fits."""
COMPACT_SOURCE = "compact"


def injected(state: SessionState) -> list[str]:
    """Keys injected since the last compaction; a corrupt value counts as none."""
    value = state.get(INJECTED_KEY, [])
    return [key for key in value if isinstance(key, str)] if isinstance(value, list) else []


def wanted_sources(event: HookEvent, call: ToolCall) -> tuple[bool, bool]:
    """(path rules, articles) this call may inject, by tool and event.

    Claude edits get no path rules (native). An OpenCode PreToolUse inject degrades to allow, so
    the runner does not remember it and the PostToolUse of the same call injects.
    """
    if event.kind is EventKind.PRE_TOOL and call.kind is ToolKind.EDIT:
        return event.tool != CLAUDE, True
    if event.kind is EventKind.POST_TOOL and event.tool == OPENCODE and call.failed is not True:
        return call.kind in (ToolKind.READ, ToolKind.EDIT), call.kind is ToolKind.EDIT
    return False, False


def candidates(event: HookEvent, context: HookContext, call: ToolCall) -> list[Snippet]:
    """Snippets that cover the call's files and were not injected since the last compaction."""
    rules, articles = wanted_sources(event, call)
    if not (rules or articles) or not call.paths:
        return []
    rel_paths = [relative(path, event.cwd, context.root) for path in call.paths]
    sources = (rule_snippets(context.root) if rules else []) + (
        article_snippets(context.root) if articles else []
    )
    done = set(injected(context.state))
    return [snippet for snippet in sources if snippet.key not in done and snippet.covers(rel_paths)]


def within_cap(snippets: list[Snippet]) -> tuple[list[Snippet], list[str]]:
    """The snippets that fit in MAX_LINES lines, and their lines. The first one always goes whole."""
    taken: list[Snippet] = []
    lines: list[str] = []
    for snippet in snippets:
        if taken and len(lines) + len(snippet.lines) > MAX_LINES:
            break
        taken.append(snippet)
        lines.extend(snippet.lines)
    return taken, lines


def inject_path_rules(event: HookEvent, context: HookContext) -> Decision:
    """PreToolUse and PostToolUse handler: inject the new rules and articles for the call's files."""
    call = event.call
    if call is None:
        return Decision.allow()
    taken, lines = within_cap(candidates(event, context, call))
    if not taken:
        return Decision.allow()
    keys = injected(context.state) + [snippet.key for snippet in taken]
    return Decision.inject("\n".join(lines), remember=((INJECTED_KEY, keys),))


def reset_path_rules(event: HookEvent, context: HookContext) -> Decision:
    """SessionStart (source `compact`) and PreCompact handler: forget what was injected."""
    if event.kind is EventKind.PRE_COMPACT or event.detail == COMPACT_SOURCE:
        context.state.set(INJECTED_KEY, [])
    return Decision.allow()
