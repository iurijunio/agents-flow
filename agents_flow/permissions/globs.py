"""Neutral path globs (`**`, `*`, `{a,b}`) turned into the forms a tool's permission rules accept."""

import re

BRACES = re.compile(r"\{([^{}]*)\}")


def prefix_glob(command: str) -> str:
    """The whole-command glob of a command prefix; in Claude and OpenCode it also matches the bare command."""
    return f"{command} *"


def expand_braces(glob: str) -> tuple[str, ...]:
    """Every glob a brace group stands for, in order: `a.{x,y}` gives `a.x`, `a.y`."""
    found = BRACES.search(glob)
    if found is None:
        return (glob,)
    head, tail = glob[: found.start()], glob[found.end() :]
    return tuple(
        expanded for option in found.group(1).split(",") for expanded in expand_braces(head + option + tail)
    )


def opencode_globs(glob: str) -> tuple[str, ...]:
    """OpenCode globs: `*` already crosses `/`, so `**/` and `**` become `*`.

    OpenCode matches the whole path, which may be absolute, so a glob anchored at the project root
    also gets a `*/` form; that form also matches a nested folder, which errs on the safe side.
    """
    result: list[str] = []
    for single in expand_braces(glob):
        flat = single.replace("**/", "*").replace("**", "*")
        forms = (flat,) if flat.startswith("*") else (flat, f"*/{flat}")
        result.extend(form for form in forms if form not in result)
    return tuple(result)
