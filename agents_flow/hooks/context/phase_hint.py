"""SessionStart: a fixed phase hint while the project has no `docs/product.md`.

No code yet: start with the `brainstorm` skill. Code: run the `discovery` skill. The text never
changes, so it does not break the prompt cache.
"""

import logging
import os
from pathlib import Path

from agents_flow.hooks.events import Decision, HookEvent
from agents_flow.hooks.handlers import HookContext

DOCS_FOLDER = "docs"
PRODUCT_DOC = Path(DOCS_FOLDER) / "product.md"
DOC_SUFFIX = ".md"
ROOT_KIT_FILES = frozenset({"opencode.json"})
"""Root files the kit installer writes outside dot folders (see `install/tool_config/`)."""
NEW_PROJECT_HINT = f"No {PRODUCT_DOC.as_posix()} and no code yet: start with the `brainstorm` skill."
EXISTING_CODE_HINT = f"No {PRODUCT_DOC.as_posix()}: run the `discovery` skill to map this repository first."
LOGGER = logging.getLogger(__name__)


def is_hidden(name: str) -> bool:
    """True for a dot file or dot folder."""
    return name.startswith(".")


def log_walk_error(error: OSError) -> None:
    """Log a folder the walk cannot read; the walk goes on without it."""
    LOGGER.warning("agents-flow: phase hint skips %s: %s", error.filename, error)


def has_code(root: Path) -> bool:
    """True when any file counts as code.

    Not code: files under `docs/` (at the root), dot folders and dot files (`.gitignore`,
    `.gitattributes`), `*.md` (`AGENTS.md`, `CLAUDE.md`) and the root config files the kit
    installs (ROOT_KIT_FILES).
    """
    for folder, subfolders, files in os.walk(root, onerror=log_walk_error):
        at_root = Path(folder) == root
        subfolders[:] = [
            name for name in subfolders if not is_hidden(name) and not (at_root and name == DOCS_FOLDER)
        ]
        for name in files:
            kit_file = at_root and name.lower() in ROOT_KIT_FILES
            if not (is_hidden(name) or kit_file or name.lower().endswith(DOC_SUFFIX)):
                return True
    return False


def inject_phase_hint(event: HookEvent, context: HookContext) -> Decision:
    """Inject the phase hint when `docs/product.md` is missing; otherwise allow."""
    if (context.root / PRODUCT_DOC).is_file():
        return Decision.allow()
    return Decision.inject(EXISTING_CODE_HINT if has_code(context.root) else NEW_PROJECT_HINT)
