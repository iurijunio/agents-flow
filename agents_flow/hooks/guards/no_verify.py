"""`git commit` flags that skip the git hooks: `--no-verify` or `-n`, also inside a short flag group.

Native rules catch the flag only right after `commit` (Codex) or by a whole-command glob (Claude,
OpenCode); this reads every argument. A short group stops at the first flag that takes a value
(`-mn` is `-m` with the message "n"), and the word after a value flag is that value.
"""

NO_VERIFY = "--no-verify"
SHORTEST_ABBREVIATION = len("--no-veri")  # git takes unique prefixes of long options
SHORT_FLAG = "n"
SHORT_VALUE_FLAGS = frozenset("mFcCt")
SHORT_ATTACHED_ONLY = frozenset("Su")
LONG_VALUE_FLAGS = frozenset(
    {
        "--message",
        "--file",
        "--author",
        "--date",
        "--reuse-message",
        "--reedit-message",
        "--fixup",
        "--squash",
        "--template",
        "--cleanup",
        "--trailer",
        "--pathspec-from-file",
    }
)


def short_group(word: str) -> tuple[bool, bool]:
    """(has `-n`, the next word is a value) for one short flag group such as `-anm`."""
    for index, char in enumerate(word[1:], start=1):
        if char == SHORT_FLAG:
            return True, False
        if char in SHORT_ATTACHED_ONLY:
            return False, False
        if char in SHORT_VALUE_FLAGS:
            return False, index == len(word) - 1
    return False, False


def is_no_verify_word(word: str) -> bool:
    """`--no-verify`, its abbreviation down to `--no-veri`, with or without `=<value>`."""
    name = word.split("=", 1)[0]
    return len(name) >= SHORTEST_ABBREVIATION and NO_VERIFY.startswith(name)


def skips_hooks(arguments: list[str]) -> bool:
    """True when the `git commit` arguments hold `--no-verify` or `-n` as a flag."""
    takes_value = False
    for word in arguments:
        if takes_value:
            takes_value = False
        elif word == "--":
            return False
        elif is_no_verify_word(word):
            return True
        elif word.startswith("--"):
            takes_value = word in LONG_VALUE_FLAGS
        elif word.startswith("-") and len(word) > 1:
            found, takes_value = short_group(word)
            if found:
                return True
    return False
