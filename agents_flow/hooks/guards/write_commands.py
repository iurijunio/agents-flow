"""Files that one write command creates or changes, read from its words (used by `shell_writes`).

PowerShell cmdlets (`Set-Content`, `Add-Content`, `Out-File`, `New-Item`, `Tee-Object`,
`Copy-Item`, `Move-Item`, `Rename-Item` and their aliases) bind `-Path`, `-LiteralPath`,
`-FilePath`, `-Destination`, `-Name` and `-NewName` by name, by unique prefix or by position.
POSIX tools: `tee` files, `sed -i` files, and the destination of `cp` and `mv` (also `-t`).
A copy or move also yields
`<destination>/<source name>`, so a copy into a folder is caught without a file system lookup.
Out of scope: `touch`, `dd of=`, `install`, `ln` and code run inline.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum

from agents_flow.hooks.shell_words import operands, program_name


class Role(Enum):
    """What a PowerShell parameter carries."""

    PATH = "path"
    DESTINATION = "destination"
    NAME = "name"
    NEW_NAME = "new_name"
    VALUE = "value"
    SWITCH = "switch"


PARAMETERS = {
    **dict.fromkeys(("path", "literalpath", "pspath", "lp", "filepath"), Role.PATH),
    "destination": Role.DESTINATION,
    "name": Role.NAME,
    "newname": Role.NEW_NAME,
    **dict.fromkeys(
        [
            "value",
            "encoding",
            "itemtype",
            "type",
            "stream",
            "filter",
            "include",
            "exclude",
            "width",
            "inputobject",
            "credential",
            "variable",
            "tosession",
            "fromsession",
        ],
        Role.VALUE,
    ),
    **dict.fromkeys(
        [
            "force",
            "append",
            "noclobber",
            "nonewline",
            "passthru",
            "whatif",
            "confirm",
            "recurse",
            "container",
            "asbytestream",
        ],
        Role.SWITCH,
    ),
}
CMD_SWITCH = re.compile(r"^/-?[A-Za-z]$")
IN_PLACE = re.compile(r"^(-[A-Za-z]*i|--in-place)")
SED_SCRIPT_FLAGS = frozenset({"-e", "--expression", "-f", "--file"})
SED_VALUE_FLAGS = SED_SCRIPT_FLAGS | {"-l", "--line-length"}
COPY_TARGET_FLAGS = frozenset({"-t", "--target-directory"})
COPY_VALUE_FLAGS = frozenset({"-S", "--suffix"})


@dataclass
class Arguments:
    """PowerShell arguments: named values by role, and positional words."""

    named: dict[Role, list[str]] = field(default_factory=dict)
    positional: list[str] = field(default_factory=list)


def role(flag: str) -> Role:
    """Role of a PowerShell parameter: exact name, else a prefix of names of one role, else a switch."""
    name = flag.lstrip("-").casefold()
    if name in PARAMETERS:
        return PARAMETERS[name]
    roles = {kind for known, kind in PARAMETERS.items() if known.startswith(name)}
    return roles.pop() if len(roles) == 1 else Role.SWITCH


def ps_arguments(stage_words: list[str]) -> Arguments:
    """Named and positional arguments; `-Path:x` and `-Path x` both bind."""
    result = Arguments()
    index = 0
    while index < len(stage_words):
        word = stage_words[index]
        index += 1
        if not word.startswith("-") or word == "-":
            result.positional.append(word)
            continue
        flag, colon, value = word.partition(":")
        kind = role(flag)
        if kind is Role.SWITCH:
            continue
        if not colon and index < len(stage_words):
            value = stage_words[index]
            index += 1
        result.named.setdefault(kind, []).append(value)
    return result


def bound(arguments: Arguments, order: tuple[Role, ...]) -> dict[Role, list[str]]:
    """Named values, with positional words bound in `order` to the roles not given by name."""
    result = dict(arguments.named)
    free = [kind for kind in order if kind not in result]
    for word, kind in zip(arguments.positional, free, strict=False):
        result[kind] = [word]
    return result


def values(roles: dict[Role, list[str]], kind: Role) -> list[str]:
    """Values of a role; a PowerShell list `a,b` gives each item."""
    return [item for value in roles.get(kind, []) for item in value.split(",") if item]


PATH_SEPARATORS = "/\\"


def joined(folder: str, name: str) -> str:
    return name if folder in ("", ".") else folder.rstrip(PATH_SEPARATORS) + "/" + name


def base_name(path: str) -> str:
    return re.split(r"[\\/]", path.rstrip("/\\"))[-1]


def parent(path: str) -> str:
    """Folder part of the path, '' for a bare name."""
    trimmed = path.rstrip("/\\")
    return trimmed[: len(trimmed) - len(base_name(trimmed))].rstrip("/\\")


def copy_targets(destinations: list[str], sources: list[str]) -> list[str]:
    """Each destination, and each destination as a folder holding each source."""
    return [
        target
        for destination in destinations
        for target in (destination, *(joined(destination, base_name(source)) for source in sources))
    ]


def writer_targets(stage_words: list[str]) -> list[str]:
    """`Set-Content`, `Add-Content`, `Out-File`, `Tee-Object`, `New-Item` (with `-Name`) targets."""
    roles = bound(ps_arguments(stage_words[1:]), (Role.PATH,))
    paths = values(roles, Role.PATH)
    names = values(roles, Role.NAME)
    if names:
        return [joined(path, name) for path in paths or ["."] for name in names]
    return paths


def ps_copy_targets(stage_words: list[str]) -> list[str]:
    """`Copy-Item` and `Move-Item` destinations; also `copy` and `move` of cmd (`/Y` ignored)."""
    arguments = ps_arguments([word for word in stage_words[1:] if not CMD_SWITCH.match(word)])
    roles = bound(arguments, (Role.PATH, Role.DESTINATION))
    return copy_targets(values(roles, Role.DESTINATION), values(roles, Role.PATH))


def is_destination_alias(flag: str) -> bool:
    """`-Destination` or a unique prefix of it with two letters or more (PowerShell `cp` and `mv`)."""
    name = flag.removeprefix("-")
    return len(name) > 1 and not name.startswith("-") and role(flag) is Role.DESTINATION


def posix_copy_targets(stage_words: list[str]) -> list[str]:
    """`cp` and `mv` destination: `-t folder`, `-Destination x` (PowerShell alias), else the last operand."""
    folders: list[str] = []
    rest: list[str] = []
    index = 1
    while index < len(stage_words):
        word = stage_words[index]
        index += 1
        flag, equals, value = word.partition("=")
        takes_value = flag in COPY_TARGET_FLAGS or is_destination_alias(flag)
        if (takes_value or flag in COPY_VALUE_FLAGS) and not equals and index < len(stage_words):
            value = stage_words[index]
            index += 1
        if takes_value:
            folders.append(value)
        elif word == "--":
            rest.extend(stage_words[index:])
            break
        elif not word.startswith("-") or word == "-":
            rest.append(word)
    if folders:
        return copy_targets(folders, rest)
    return copy_targets(rest[-1:], rest[:-1]) if len(rest) > 1 else []


def sed_targets(stage_words: list[str]) -> list[str]:
    """Files of `sed -i` / `--in-place`; the first operand is the script unless `-e` or `-f` gave it."""
    arguments = stage_words[1:]
    if not any(IN_PLACE.match(word) for word in arguments):
        return []
    files: list[str] = []
    has_script = False
    index = 0
    while index < len(arguments):
        word = arguments[index]
        index += 1
        flag = word.partition("=")[0]
        has_script = has_script or flag in SED_SCRIPT_FLAGS
        if word in SED_VALUE_FLAGS:
            index += 1
        elif word and (not word.startswith("-") or word == "-"):
            files.append(word)
    return files if has_script else files[1:]


def rename_targets(stage_words: list[str]) -> list[str]:
    """`Rename-Item` and cmd `ren`: the new name, in the folder of the renamed path."""
    roles = bound(ps_arguments(stage_words[1:]), (Role.PATH, Role.NEW_NAME))
    paths = values(roles, Role.PATH)
    return [joined(parent(path), name) for path in paths for name in values(roles, Role.NEW_NAME)]


TARGETS: dict[str, Callable[[list[str]], list[str]]] = {
    **dict.fromkeys(
        ("set-content", "sc", "add-content", "ac", "out-file", "new-item", "ni", "tee-object"), writer_targets
    ),
    **dict.fromkeys(("copy-item", "cpi", "copy", "move-item", "mi", "move"), ps_copy_targets),
    **dict.fromkeys(("cp", "mv"), posix_copy_targets),
    **dict.fromkeys(("rename-item", "rni", "ren", "rename"), rename_targets),
    "tee": operands,
    "sed": sed_targets,
}


def command_targets(stage_words: list[str]) -> list[str]:
    """Files the command writes, or [] for a command that is not a known writer."""
    reader = TARGETS.get(program_name(stage_words[0]))
    return reader(stage_words) if reader else []
