"""Split a shell command line into pipelines and words, for POSIX shells and PowerShell.

Best effort, no shell semantics: outside quotes, `&&`, `||`, `;` and new lines end a pipeline
and `|` splits it into stages. Backslashes stay literal, so Windows paths survive.
"""

import re
import shlex

TOKEN = re.compile(r"""'[^']*'|"[^"]*"|&&|\|\||\||;|\r?\n|[^'"&|;\r\n]+|.""", re.DOTALL)
LIST_SEPARATORS = frozenset({"&&", "||", ";", "\n", "\r\n"})
PIPE = "|"
ENV_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
PREFIX_WORDS = frozenset({"sudo", "command", "exec", "time", "nohup"})


def words(stage: str) -> list[str]:
    """Words of one stage; quotes are removed, backslashes kept. Unbalanced quotes: split on spaces."""
    lexer = shlex.shlex(stage, posix=True, punctuation_chars=False)
    lexer.whitespace_split = True
    lexer.escape = ""
    try:
        return list(lexer)
    except ValueError:  # swallow: an unbalanced quote falls back to a plain split
        return stage.split()


def command_words(stage: str) -> list[str]:
    """Words of one stage without leading env assignments and wrappers such as `sudo`."""
    return without_prefixes(words(stage))


def without_prefixes(stage_words: list[str]) -> list[str]:
    """The words without leading env assignments and wrappers such as `sudo`."""
    result = stage_words
    while result and (ENV_ASSIGNMENT.match(result[0]) or result[0] in PREFIX_WORDS):
        result = result[1:]
    return result


def split_text(command: str) -> list[list[str]]:
    """Raw stage texts per pipeline; separators inside quotes are text."""
    result: list[list[str]] = [[""]]
    for token in TOKEN.findall(command):
        if token in LIST_SEPARATORS:
            result.append([""])
        elif token == PIPE:
            result[-1].append("")
        else:
            result[-1][-1] += token
    return result


def pipelines(command: str) -> list[list[list[str]]]:
    """Pipelines of the command; each is a list of stages; each stage is its command words."""
    result = []
    for part in split_text(command):
        stages = [stage for stage in map(command_words, part) if stage]
        if stages:
            result.append(stages)
    return result


def stages(command: str) -> list[list[str]]:
    """Every stage of every pipeline, in order."""
    return [stage for pipeline in pipelines(command) for stage in pipeline]


def program_name(word: str) -> str:
    """Compare form of a program name: no case, no `.exe` (PowerShell and Windows)."""
    return word.casefold().removesuffix(".exe")


def operands(stage_words: list[str], skip: int = 1) -> list[str]:
    """Words after the first `skip` words that are not flags (words starting with `-`)."""
    return [word for word in stage_words[skip:] if not word.startswith("-")]


def normalized(command: str) -> str:
    """One-line form of the command for comparing repeats: runs of white space become one space."""
    return " ".join(command.split())
