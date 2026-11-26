"""Shell commands that need a D2 decision: push, package install or runner, delete.

Covers what native prefix rules miss: flags after the prefix (`git push origin main --force`),
git global options before the subcommand, package runners (`npx`, `uvx`, ...), and deletes run
through `bash -c`, `pwsh -Command`, `cmd /c` or inline `python -c` / `node -e` code.
"""

import re
from dataclasses import dataclass

from agents_flow.hooks.shell_words import operands, stages

PUSH = "git push"
FORCE_PUSH = "git force push"
INSTALL = "package install"
DELETE = "file or folder delete"
INSTALLERS = frozenset(
    {"pip", "pip3", "uv", "poetry", "pipenv", "conda", "npm", "pnpm", "yarn", "bun", "cargo", "go"}
    | {"gem", "composer", "dotnet", "apt", "apt-get", "brew"}
)
INSTALL_VERBS = frozenset({"install", "add", "i", "get"})
RUNNERS = frozenset({"npx", "bunx", "uvx", "pnpx"})
RUNNER_VERBS = {"pnpm": "dlx", "yarn": "dlx", "bun": "x", "pipx": "run", "npm": "exec", "uv": "tool"}
DELETERS = frozenset({"rm", "rmdir", "rd", "del", "erase", "unlink", "shred", "remove-item", "ri"})
GIT_DELETE_VERBS = frozenset({"rm", "clean"})
GIT_VALUE_FLAGS = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"})
FORCE_FLAGS = frozenset({"-f", "--force", "--force-with-lease", "--force-if-includes", "--mirror"})
PYTHON = re.compile(r"^(python[0-9.]*|py)(\.exe)?$", re.IGNORECASE)
INLINE_SHELLS = frozenset({"bash", "sh", "zsh", "dash", "pwsh", "powershell", "cmd"})
SHELL_FLAG = re.compile(r"^(-[a-z]*c|-command|/c|/k)$", re.IGNORECASE)
CODE_FLAGS = frozenset({"-c", "-e", "--eval"})
CODE_RUNNERS = re.compile(r"^(python[0-9.]*|py|node|deno|ruby|perl)(\.exe)?$", re.IGNORECASE)
CODE_DELETE = re.compile(
    r"shutil\.rmtree|os\.(remove|unlink|rmdir|removedirs)\b|\.(rm|unlink|rmdir)(Sync)?\("
    r"|FileUtils\.rm|\bunlink\s*\(",
)
MAX_DEPTH = 3


@dataclass(frozen=True)
class Finding:
    """One D2 case. `targets` lists the paths of a plain delete; empty means the paths are unknown."""

    what: str
    targets: tuple[str, ...] = ()


def program(stage: list[str]) -> list[str]:
    """Stage words with `python -m` and `xargs` removed: `python -m pip install` reads as `pip install`."""
    if PYTHON.match(stage[0]) and stage[1:2] == ["-m"]:
        return stage[2:]
    if stage[0] == "xargs":
        return operands(stage) or stage
    return stage


def git_subcommand(stage: list[str]) -> tuple[str, list[str]]:
    """The git subcommand after global options and its arguments, else ('', [])."""
    if not stage or stage[0] != "git":
        return "", []
    index = 1
    while index < len(stage):
        word = stage[index]
        if word in GIT_VALUE_FLAGS:
            index += 2
        elif word.startswith("-"):
            index += 1
        else:
            return word, stage[index + 1 :]
    return "", []


def git_finding(stage: list[str]) -> Finding | None:
    """Push (force when a force flag or a `+ref` follows) or a git delete."""
    subcommand, arguments = git_subcommand(stage)
    if subcommand == "push":
        forced = any(word in FORCE_FLAGS or word.startswith("+") for word in arguments)
        return Finding(FORCE_PUSH if forced else PUSH)
    if subcommand in GIT_DELETE_VERBS:
        return Finding(DELETE, tuple(operands(arguments, skip=0)))
    return None


def is_install(stage: list[str]) -> bool:
    """A package manager install, or a runner that fetches and runs a package."""
    name = stage[0].lower()
    if name in RUNNERS:
        return True
    if RUNNER_VERBS.get(name) in stage[1:3]:
        return True
    return name in INSTALLERS and any(word in INSTALL_VERBS for word in stage[1:3])


def inline_code(stage: list[str]) -> tuple[str, str] | None:
    """('shell', command) or ('code', source) when the stage runs inline text, else None."""
    is_shell = stage[0].lower().removesuffix(".exe") in INLINE_SHELLS
    is_code = CODE_RUNNERS.match(stage[0]) is not None
    for index, word in enumerate(stage[1:-1], start=1):
        if is_shell and SHELL_FLAG.match(word):
            return "shell", " ".join(stage[index + 1 :])
        if is_code and word in CODE_FLAGS:
            return "code", stage[index + 1]
    return None


def is_find_delete(stage: list[str]) -> bool:
    """`find ... -delete` or `find ... -exec rm ...`."""
    if stage[0] != "find":
        return False
    return "-delete" in stage or any(word.lower() in DELETERS for word in stage[1:])


def stage_findings(stage: list[str], depth: int) -> list[Finding]:
    """D2 cases of one stage, looking inside inline shells and code."""
    stage = program(stage)
    if git := git_finding(stage):
        return [git]
    if is_install(stage):
        return [Finding(INSTALL)]
    if stage[0].lower() in DELETERS:
        return [Finding(DELETE, tuple(operands(stage)))]
    if is_find_delete(stage):
        return [Finding(DELETE)]
    return inline_findings(stage, depth)


def inline_findings(stage: list[str], depth: int) -> list[Finding]:
    """D2 cases inside an inline shell command, or a delete in inline code."""
    inline = inline_code(stage)
    if inline is None:
        return []
    kind, text = inline
    if kind == "shell":
        return findings(text, depth + 1)
    return [Finding(DELETE)] if CODE_DELETE.search(text) else []


def findings(command: str, depth: int = 0) -> list[Finding]:
    """Every D2 case in the command, in order. Nesting deeper than MAX_DEPTH counts as a delete."""
    if depth > MAX_DEPTH:
        return [Finding(DELETE)]
    return [found for stage in stages(command) for found in stage_findings(stage, depth)]
