"""Files named in an `apply_patch` style patch (Codex `apply_patch`, OpenCode `patch`).

Codex can also run `apply_patch` as a shell command with the patch inline.
"""

import re

PATCH_FILE = re.compile(r"^\*\*\* (?:Add|Update|Delete) File: (.+)$", re.MULTILINE)
PATCH_TOOL = "apply_patch"
PATCH_BEGIN = "*** Begin Patch"
PATCH_DELETE = re.compile(r"^\*\*\* Delete File: (.+)$", re.MULTILINE)


def patch_paths(patch: str) -> tuple[str, ...]:
    """Every file the patch adds, updates or deletes, in patch order."""
    return tuple(path.strip() for path in PATCH_FILE.findall(patch))


def patch_deletes(patch: str) -> tuple[str, ...]:
    """The files the patch deletes."""
    return tuple(path.strip() for path in PATCH_DELETE.findall(patch))


def is_patch_command(command: str) -> bool:
    """True for a shell command that runs `apply_patch` with an inline patch."""
    return PATCH_TOOL in command and PATCH_BEGIN in command
