"""Small rule sets for the tool config tests."""

from agents_flow.permissions.rules import Category, Effect, PermissionRule

ASK_PUSH = PermissionRule(Category.PUSH, Effect.ASK, "Push needs the user.", commands=("git push",))
ASK_MIGRATION = PermissionRule(
    Category.MIGRATION,
    Effect.ASK,
    "Migration needs the user.",
    claude_paths=("**/migrations/**",),
    opencode_paths=("migrations/*",),
)
DENY_FORCE = PermissionRule(
    Category.PUSH,
    Effect.DENY,
    "Force push is blocked.",
    shell_globs=("git push *--force*",),
    codex_prefixes=(("git", "push", ("--force", "-f")),),
)
RULES = (ASK_PUSH, ASK_MIGRATION, DENY_FORCE)
