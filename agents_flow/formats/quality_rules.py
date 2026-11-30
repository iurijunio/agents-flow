"""Quality gate rule ids: the names used in `[quality] off` and in every gate message."""

FILE_LINES = "file-lines"
FUNCTION_LINES = "function-lines"
PARAMS = "params"
SWALLOWED_EXCEPT = "swallowed-except"
PRIVATE_USE = "private-use"
IMPORT_ALIAS = "import-alias"
ENGLISH = "english"
SYNTAX = "syntax"

RULE_IDS: tuple[str, ...] = (
    FILE_LINES,
    FUNCTION_LINES,
    PARAMS,
    SWALLOWED_EXCEPT,
    PRIVATE_USE,
    IMPORT_ALIAS,
    ENGLISH,
)
"""Every id that `[quality] off` accepts. `SYNTAX` cannot be turned off."""

MEASURED_RULES = frozenset({FILE_LINES, FUNCTION_LINES, PARAMS})
"""Rules whose findings carry a measure and a limit (lines, parameters)."""
