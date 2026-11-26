"""Stop check: untracked temporary files at the end of a turn.

Each junk file is rejected once: a turn end that shows only files already reported passes.
"""

import re
from pathlib import PurePosixPath

from agents_flow.hooks.events import Decision, HookEvent
from agents_flow.hooks.handlers import HookContext
from agents_flow.hooks.repo_files import untracked_files
from agents_flow.hooks.text_lists import short_list

JUNK_SUFFIXES = frozenset({".tmp", ".bak", ".orig"})
JUNK_WORD = re.compile(r"(?:^|[._-])(?:scratch|debug)(?:[._-]|$)", re.IGNORECASE)
REPORTED_KEY = "junk_reported"


def is_junk(path: str) -> bool:
    """True for a temporary-looking file name: a junk suffix, or the word scratch or debug."""
    name = PurePosixPath(path).name
    return PurePosixPath(name).suffix.lower() in JUNK_SUFFIXES or bool(JUNK_WORD.search(name))


def check_junk(event: HookEvent, context: HookContext) -> Decision:
    """Reject the turn end once for each new untracked junk file."""
    junk = sorted(path for path in untracked_files(context.root) if is_junk(path))
    reported = context.state.get(REPORTED_KEY, [])
    known = set(reported) if isinstance(reported, list) else set()
    new = [path for path in junk if path not in known]
    if not new:
        return Decision.allow()
    context.state.set(REPORTED_KEY, sorted(known | set(new)))
    return Decision.block(
        f"Turn end rejected (once): {len(new)} untracked temporary files: {short_list(new)}."
        " Delete each file you created for this task, or tell the user why it must stay."
    )
