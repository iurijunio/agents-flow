"""SubagentStop check: the return must follow the envelope of `kit/partials/return-contract.md`.

A bad return is rejected once. The next return of that agent passes and its name is added to the
state map `envelope_unchecked` (agent -> count) for the reviewer.
"""

import re

from agents_flow.hooks.events import Decision, HookEvent
from agents_flow.hooks.handlers import HookContext

RESULT_LINE_CAP = 5
STATUS_LINE = re.compile(r"^STATUS:\s*(done|blocked|failed)\s*$", re.MULTILINE)
FIELD_LINE = "^{name}:"
FIELDS = ("RESULT", "EVIDENCE", "DECISION_NEEDED")
RESULT_BODY = re.compile(r"^RESULT:(.*?)^EVIDENCE:", re.MULTILINE | re.DOTALL)
REJECTED_KEY = "envelope_rejected.{agent}"
UNCHECKED_KEY = "envelope_unchecked"
UNNAMED_AGENT = "subagent"


def result_lines(text: str) -> int:
    """Non-empty lines between `RESULT:` and `EVIDENCE:`, the text after `RESULT:` included."""
    match = RESULT_BODY.search(text)
    if match is None:
        return 0
    return sum(1 for line in match.group(1).splitlines() if line.strip())


def envelope_problems(text: str, char_cap: int) -> list[str]:
    """What the return lacks or breaks, one short item per problem."""
    problems = [] if STATUS_LINE.search(text) else ["STATUS line with done, blocked or failed"]
    problems += [
        f"{name} field" for name in FIELDS if not re.search(FIELD_LINE.format(name=name), text, re.MULTILINE)
    ]
    lines = result_lines(text)
    if lines > RESULT_LINE_CAP:
        problems.append(f"RESULT has {lines} lines; the cap is {RESULT_LINE_CAP}")
    if len(text) > char_cap:
        problems.append(f"return has {len(text)} characters; the cap is {char_cap}")
    return problems


def rejection(problems: list[str], char_cap: int) -> str:
    """Reason text that tells the subagent what to fix."""
    return (
        "Return rejected (once): it is outside the envelope. Fix: "
        + "; ".join(problems)
        + f". Return only STATUS, RESULT ({RESULT_LINE_CAP} lines or fewer), EVIDENCE and"
        f" DECISION_NEEDED, in {char_cap} characters or fewer."
        " Put long output in a file and give its path in EVIDENCE."
    )


def mark_unchecked(context: HookContext, agent: str) -> None:
    """Count a return of `agent` that passed without a valid envelope."""
    unchecked = context.state.get(UNCHECKED_KEY, {})
    counts = dict(unchecked) if isinstance(unchecked, dict) else {}
    context.state.set(UNCHECKED_KEY, {**counts, agent: counts.get(agent, 0) + 1})


def check_envelope(event: HookEvent, context: HookContext) -> Decision:
    """Reject a bad subagent return once; let the second attempt pass and mark it unchecked."""
    char_cap = context.config.envelope_char_cap
    problems = envelope_problems(event.text, char_cap)
    agent = event.agent or UNNAMED_AGENT
    key = REJECTED_KEY.format(agent=agent)
    if not problems:
        context.state.set(key, False)
        return Decision.allow()
    if event.repeated or context.state.get(key):
        context.state.set(key, False)
        mark_unchecked(context, agent)
        return Decision.allow()
    context.state.set(key, True)
    return Decision.block(rejection(problems, char_cap))
