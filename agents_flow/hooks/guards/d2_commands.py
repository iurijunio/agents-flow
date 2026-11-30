"""Shell commands that need a D2 decision.

The plain command prefixes come from the vendored `rules.toml` (one source, see
`agents_flow/permissions/rules.py`). This module adds what native prefix rules miss: flags after
the prefix (`git push origin main --force`), git global options before the subcommand, package
runners (`npx`, `uvx`, ...), `git commit` flags that skip the hooks (`no_verify`), and deletes run
through `bash -c`, `pwsh -Command`, `cmd /c`, `find -delete` or inline `python -c` / `node -e`
code. Those extra cases follow their category: when the project turned every rule of a category
off, they stop too (a forced push always counts).
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass

from agents_flow.hooks.guards.no_verify import skips_hooks
from agents_flow.hooks.shell_words import operands, stages
from agents_flow.permissions.rules import Category, PermissionRule

PUSH = "git push"
FORCE_PUSH = "git force push"
INSTALL = "package install"
DELETE = "file or folder delete"
NO_VERIFY = "commit that skips the git hooks"
WHAT = {
    Category.PUSH: PUSH,
    Category.BRANCH: "branch change or history rewrite",
    Category.DEPENDENCY: INSTALL,
    Category.DELETE: DELETE,
    Category.MIGRATION: "migration",
    Category.COMMIT: NO_VERIFY,
}
RUNNERS = frozenset({"npx", "bunx", "uvx", "pnpx"})
RUNNER_VERBS = {"pnpm": "dlx", "yarn": "dlx", "bun": "x", "pipx": "run", "npm": "exec", "uv": "tool"}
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
Prefix = tuple[str, ...]


@dataclass(frozen=True)
class Finding:
    """One D2 case. `targets` lists the paths of a plain delete; empty means the paths are unknown."""

    what: str
    targets: tuple[str, ...] = ()


@dataclass(frozen=True)
class CommandRules:
    """D2 command prefixes with their category, longest first. Words are in `word_key` form."""

    prefixes: tuple[tuple[Prefix, Category], ...] = ()
    categories: frozenset[Category] = frozenset(Category)

    def single_words(self, category: Category) -> frozenset[str]:
        """One-word prefixes of a category (`rm`, `del`, ...)."""
        return frozenset(prefix[0] for prefix, kind in self.prefixes if kind is category and len(prefix) == 1)


def word_key(word: str, position: int) -> str:
    """Compare form of a word: the program name ignores case and `.exe` (PowerShell, Windows)."""
    return word.casefold().removesuffix(".exe") if position == 0 else word


def command_rules(rules: Iterable[PermissionRule]) -> CommandRules:
    """The `commands` prefixes of every rule, and the categories the rules cover."""
    rules = tuple(rules)
    found = {
        tuple(word_key(word, index) for index, word in enumerate(command.split(" "))): rule.category
        for rule in rules
        for command in rule.commands
    }
    ordered = sorted(found.items(), key=lambda item: -len(item[0]))
    return CommandRules(tuple(ordered), frozenset(rule.category for rule in rules))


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


def without_git_options(stage: list[str]) -> list[str]:
    """`git -C repo push` reads as `git push`; other stages stay as they are."""
    subcommand, arguments = git_subcommand(stage)
    return ["git", subcommand, *arguments] if subcommand else stage


def is_force_push(stage: list[str]) -> bool:
    """`git push` with a force flag or a `+ref` anywhere after it."""
    subcommand, arguments = git_subcommand(stage)
    return subcommand == "push" and any(word in FORCE_FLAGS or word.startswith("+") for word in arguments)


def is_no_verify(stage: list[str]) -> bool:
    """`git commit` with `--no-verify` or `-n` anywhere, also inside a short flag group."""
    subcommand, arguments = git_subcommand(stage)
    return subcommand == "commit" and skips_hooks(arguments)


def prefix_end(keys: tuple[str, ...], prefix: Prefix) -> int | None:
    """Index after the prefix in the stage, skipping flags between its words (`npm -g i`), else None."""
    index = 0
    for position, word in enumerate(prefix):
        while position and index < len(keys) and keys[index] != word and keys[index].startswith("-"):
            index += 1
        if index >= len(keys) or keys[index] != word:
            return None
        index += 1
    return index


def rule_finding(stage: list[str], rules: CommandRules) -> Finding | None:
    """The finding of the first (longest) rule prefix the stage starts with."""
    keys = tuple(word_key(word, index) for index, word in enumerate(stage))
    for prefix, category in rules.prefixes:
        end = prefix_end(keys, prefix)
        if end is not None:
            targets = operands(stage[end:], skip=0) if category is Category.DELETE else []
            return Finding(WHAT[category], tuple(targets))
    return None


def is_runner(stage: list[str]) -> bool:
    """A runner that fetches and runs a package (`npx`, `pnpm dlx`, `uv tool`, ...)."""
    name = word_key(stage[0], 0)
    return name in RUNNERS or RUNNER_VERBS.get(name) in stage[1:3]


def inline_code(stage: list[str]) -> tuple[str, str] | None:
    """('shell', command) or ('code', source) when the stage runs inline text, else None."""
    is_shell = word_key(stage[0], 0) in INLINE_SHELLS
    is_code = CODE_RUNNERS.match(stage[0]) is not None
    for index, word in enumerate(stage[1:-1], start=1):
        if is_shell and SHELL_FLAG.match(word):
            return "shell", " ".join(stage[index + 1 :])
        if is_code and word in CODE_FLAGS:
            return "code", stage[index + 1]
    return None


def is_find_delete(stage: list[str], rules: CommandRules) -> bool:
    """`find ... -delete` or `find ... -exec rm ...`."""
    if stage[0] != "find":
        return False
    deleters = rules.single_words(Category.DELETE)
    return "-delete" in stage or any(word_key(word, 0) in deleters for word in stage[1:])


def stage_findings(stage: list[str], rules: CommandRules, depth: int) -> list[Finding]:
    """D2 cases of one stage, looking inside inline shells and code."""
    stage = without_git_options(program(stage))
    if is_force_push(stage):
        return [Finding(FORCE_PUSH)]
    if is_no_verify(stage) and Category.COMMIT in rules.categories:
        return [Finding(NO_VERIFY)]
    if found := rule_finding(stage, rules):
        return [found]
    if is_runner(stage) and Category.DEPENDENCY in rules.categories:
        return [Finding(INSTALL)]
    if is_find_delete(stage, rules) and Category.DELETE in rules.categories:
        return [Finding(DELETE)]
    return inline_findings(stage, rules, depth)


def inline_findings(stage: list[str], rules: CommandRules, depth: int) -> list[Finding]:
    """D2 cases inside an inline shell command, or a delete in inline code."""
    inline = inline_code(stage)
    if inline is None:
        return []
    kind, text = inline
    if kind == "shell":
        return findings(text, rules, depth + 1)
    deletes = CODE_DELETE.search(text) is not None and Category.DELETE in rules.categories
    return [Finding(DELETE)] if deletes else []


def findings(command: str, rules: CommandRules, depth: int = 0) -> list[Finding]:
    """Every D2 case in the command, in order. Nesting deeper than MAX_DEPTH counts as a delete."""
    if depth > MAX_DEPTH:
        return [Finding(DELETE)] if Category.DELETE in rules.categories else []
    return [found for stage in stages(command) for found in stage_findings(stage, rules, depth)]
