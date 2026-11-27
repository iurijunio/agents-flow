"""The error that the entry modules of the skill scripts turn into a usage exit (code 2)."""


class UsageError(Exception):
    """The arguments or the project state make the command impossible to run."""
