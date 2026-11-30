"""Block on quality findings at most MAX_BLOCKS times in a row, then let the stop pass.

The caller keeps the block count in the session state. The pass carries no text: a text at a
stop makes Claude go on working, which would start the blocks again. The last block tells the
agent to report the open findings to the user.
"""

from dataclasses import dataclass

from agents_flow.hooks.events import Decision

MAX_BLOCKS = 2
BLOCKED = "Blocked ({count} of {cap}). Fix the findings, then finish."
LAST_BLOCK = "Blocked ({count} of {cap}). Fix the findings; if you cannot, list them for the user and finish."


@dataclass(frozen=True)
class CapStep:
    """The decision and the block count to store."""

    decision: Decision
    count: int


def capped_step(count: int, report: str) -> CapStep:
    """Next step after `count` blocks in a row: block with the report, or pass and reset."""
    if not report or count >= MAX_BLOCKS:
        return CapStep(Decision.allow(), 0)
    text = LAST_BLOCK if count + 1 == MAX_BLOCKS else BLOCKED
    return CapStep(Decision.block(f"{report}\n{text.format(count=count + 1, cap=MAX_BLOCKS)}"), count + 1)
