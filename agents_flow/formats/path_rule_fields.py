"""Contract rules for path rule frontmatter (`kit/rules/<name>.md`). Issues read "key: message"."""

from agents_flow.formats.field_checks import check_keys, check_name
from agents_flow.formats.path_globs import is_valid_glob

RULE_KEYS = ("name", "paths")
MAX_BODY_LINES = 40


def check_paths(value: object) -> list[str]:
    """Paths is a non-empty list of project-relative globs in the `**`, `*`, `{a,b}` subset."""
    if not isinstance(value, list) or not value:
        return ["paths: must be a non-empty list of globs"]
    return [
        f"paths: '{item}' is not a valid glob (only '**', '*' and '{{a,b}}', relative to the root)"
        for item in value
        if not isinstance(item, str) or not is_valid_glob(item)
    ]


def check_body(body: str) -> list[str]:
    """The body is not empty and has at most 40 lines."""
    lines = body.strip().splitlines()
    if not lines:
        return ["body: must not be empty"]
    if len(lines) > MAX_BODY_LINES:
        return [f"body: has {len(lines)} lines (max {MAX_BODY_LINES})"]
    return []


def validate_rule(fields: dict[str, object], body: str, stem: str) -> list[str]:
    """Run every path rule contract check and return all issues."""
    issues = check_keys(fields, RULE_KEYS)
    if "name" in fields:
        issues += check_name(fields["name"], stem)
    if "paths" in fields:
        issues += check_paths(fields["paths"])
    return issues + check_body(body)
