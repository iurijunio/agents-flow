"""Write targets of a shell command: the files it may create or change (D2 shell writes).

Best effort, no shell semantics. Targets come from output redirection (`>`, `>>`, `2>`, `&>`,
PowerShell `*>`), from write commands (see `write_commands`) and from the destination of copies
and moves. Inline shells (`bash -c`, `powershell -Command`) are searched up to the depth limit of
`d2_commands`; code run inline (`python -c`, `node -e`) is out of scope. Backslashes become
forward slashes, so Windows paths compare like POSIX paths. A `cd` (`Set-Location`, `pushd`)
earlier in the command puts its folder in front of later relative targets.
"""

import re

from agents_flow.hooks.guards.d2_commands import MAX_DEPTH, inline_code
from agents_flow.hooks.guards.write_commands import command_targets, joined
from agents_flow.hooks.shell_words import operands, program_name, split_text, without_prefixes, words

MARK = "\x00"
QUOTES = "'\""
PIECES = re.compile(r"""'[^']*'|"[^"]*"|[^'"]+|.""", re.DOTALL)
REDIRECT = re.compile(r"(?:(?<!\S)[0-9*&])?>>?(?:&(?:[0-9]+|-)(?!\S))?")
DUPLICATE = re.compile(r"&(?:[0-9]+|-)$")
CHANGE_FOLDER = frozenset({"cd", "chdir", "set-location", "sl", "pushd"})
ROOTED = re.compile(r"^([/\\~$]|[A-Za-z]:)")


def marked(stage: str) -> str:
    """The stage text with each unquoted redirection as its own word, starting with MARK."""
    return "".join(
        piece if piece[0] in QUOTES else REDIRECT.sub(lambda found: f" {MARK}{found.group()} ", piece)
        for piece in PIECES.findall(stage)
    )


def split_redirections(stage_words: list[str]) -> tuple[list[str], list[str]]:
    """(command words, redirection targets). `2>&1` and `>&2` name no file; `>&file` does."""
    rest: list[str] = []
    targets: list[str] = []
    index = 0
    while index < len(stage_words):
        word = stage_words[index]
        index += 1
        if not word.startswith(MARK):
            rest.append(word)
        elif not DUPLICATE.search(word) and index < len(stage_words):
            target = stage_words[index]
            if not target.startswith(MARK):
                targets.append(target.removeprefix("&"))
                index += 1
    return rest, targets


def stage_targets(command: list[str], targets: list[str], depth: int) -> list[str]:
    """Write targets of one pipeline stage, looking inside inline shells."""
    if not command:
        return targets
    return targets + command_targets(command) + inline_targets(command, depth)


def located(folder: str, target: str) -> str:
    """The target seen from the project: `folder/target` unless the target is rooted."""
    return target if not folder or ROOTED.match(target) else joined(folder, target)


def moved(folder: str, command: list[str]) -> str:
    """The folder after the stage: a `cd` into its first operand, else unchanged."""
    if not command or program_name(command[0]) not in CHANGE_FOLDER:
        return folder
    folders = operands(command)
    return located(folder, folders[0]) if folders else folder


def inline_targets(command: list[str], depth: int) -> list[str]:
    """Write targets of the command an inline shell runs; none for inline code."""
    inline = inline_code(command)
    if inline is None or inline[0] != "shell":
        return []
    return write_targets(inline[1], depth + 1)


def write_targets(command: str, depth: int = 0) -> list[str]:
    """Every file the command may write, in order. Nesting deeper than MAX_DEPTH is not searched."""
    if depth > MAX_DEPTH:
        return []
    folder = ""
    found: list[str] = []
    for stage in (stage for pipeline in split_text(command) for stage in pipeline):
        stage_words, targets = split_redirections(words(marked(stage)))
        stage_words = without_prefixes(stage_words)
        found += [located(folder, target) for target in stage_targets(stage_words, targets, depth) if target]
        folder = moved(folder, stage_words)
    return [target.replace("\\", "/") for target in found]
