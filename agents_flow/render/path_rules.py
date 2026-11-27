"""Render a path rule: Claude reads `.claude/rules/<name>.md` natively; the hooks of Codex and
OpenCode read the unchanged source from `.agents-flow/rules/<name>.md`."""

from pathlib import PurePosixPath

from agents_flow.config.paths import DATA_FOLDER, PATH_RULES_FOLDER
from agents_flow.definitions.path_rule_loader import RULES_FOLDER
from agents_flow.formats.path_rule import PathRule
from agents_flow.render.rendered import RenderedFile, notice
from agents_flow.render.serialize import markdown_document, yaml_frontmatter

CLAUDE_FOLDER = PurePosixPath(".claude/rules")
HOOK_FOLDER = PurePosixPath(DATA_FOLDER) / PATH_RULES_FOLDER


def claude_rule(rule: PathRule) -> RenderedFile:
    """Native Claude rule: YAML `paths`, then the body."""
    comment = notice(f"{RULES_FOLDER}/{rule.source.name}")
    frontmatter = yaml_frontmatter(comment, {"paths": list(rule.paths)})
    return RenderedFile(CLAUDE_FOLDER / f"{rule.name}.md", markdown_document(frontmatter, rule.body))


def hook_rule(rule: PathRule) -> RenderedFile:
    """Unchanged source, read by the `context/path_rules` hook."""
    return RenderedFile(HOOK_FOLDER / f"{rule.name}.md", rule.text)
