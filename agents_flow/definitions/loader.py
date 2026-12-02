"""Load and validate every agent definition of a kit folder."""

from pathlib import Path

from agents_flow.definitions.model import Access, AgentDefinition, Role, Tier
from agents_flow.definitions.rules import partial_path, validate_fields
from agents_flow.formats.definition_error import DefinitionError
from agents_flow.formats.frontmatter import RawDefinition, parse_document

AGENTS_FOLDER = "agents"
PARTIALS_FOLDER = "partials"


def compose_body(body: str, partial_texts: list[str]) -> str:
    """Append partials to the body in order, one blank line between parts."""
    parts = [text.strip() for text in [body, *partial_texts] if text.strip()]
    return "\n\n".join(parts) + "\n"


def read_text(path: Path) -> str:
    """Read a UTF-8 file. Raise DefinitionError naming the file."""
    try:
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as error:
        raise DefinitionError([f"{path}: {error}"]) from error


def read_unchanged(path: Path) -> str:
    """Read a UTF-8 file keeping its line endings and BOM. Raise DefinitionError naming the file."""
    try:
        return path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise DefinitionError([f"{path}: {error}"]) from error


def read_raw(path: Path) -> RawDefinition:
    """Read and split one file. Raise DefinitionError naming the file."""
    try:
        return parse_document(read_text(path))
    except ValueError as error:
        raise DefinitionError([f"{path}: {error}"]) from error


def build_definition(path: Path, raw: RawDefinition, partials_dir: Path) -> AgentDefinition:
    """Turn validated fields into a frozen definition with the final body."""
    partials = tuple(raw.fields["partials"])
    texts = [read_text(partial_path(partials_dir, name)) for name in partials]
    return AgentDefinition(
        name=raw.fields["name"],
        description=raw.fields["description"],
        tier=Tier(raw.fields["tier"]),
        access=Access(raw.fields["access"]),
        partials=partials,
        body=compose_body(raw.body, texts),
        source=path,
        role=Role(raw.fields.get("role", Role.SUBAGENT.value)),
        ask_before=tuple(raw.fields.get("ask_before", ())),
    )


def load_definition(path: Path, partials_dir: Path) -> AgentDefinition:
    """Load one definition. Raise DefinitionError with every issue found."""
    raw = read_raw(path)
    issues = validate_fields(raw.fields, path.stem, partials_dir)
    if issues:
        raise DefinitionError([f"{path}: {issue}" for issue in issues])
    return build_definition(path, raw, partials_dir)


def load_kit(kit_dir: Path) -> tuple[AgentDefinition, ...]:
    """Load all `agents/*.md` files of a kit. Raise one DefinitionError listing all issues."""
    agents_dir = kit_dir / AGENTS_FOLDER
    if not agents_dir.is_dir():
        raise DefinitionError([f"{agents_dir}: folder not found"])
    paths = sorted(agents_dir.glob("*.md"))
    if not paths:
        raise DefinitionError([f"{agents_dir}: no agent definitions found"])
    definitions, issues = [], []
    for path in paths:
        try:
            definitions.append(load_definition(path, kit_dir / PARTIALS_FOLDER))
        except DefinitionError as error:
            issues.extend(error.issues)
    if issues:
        raise DefinitionError(issues)
    return tuple(definitions)
