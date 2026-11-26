"""Split a definition file into its TOML frontmatter and its Markdown body."""

import tomllib
from dataclasses import dataclass

FENCE = "+++"


@dataclass(frozen=True)
class RawDefinition:
    """Frontmatter fields before validation, and the body as written."""

    fields: dict[str, object]
    body: str


def split_document(text: str) -> tuple[str, str]:
    """Return (frontmatter, body). Raise ValueError when a fence is missing."""
    lines = text.replace("\r\n", "\n").split("\n")
    if lines[0].strip() != FENCE:
        raise ValueError(f"file must start with a '{FENCE}' line")
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() == FENCE:
            return "\n".join(lines[1:index]), "\n".join(lines[index + 1 :])
    raise ValueError(f"closing '{FENCE}' line is missing")


def parse_document(text: str) -> RawDefinition:
    """Parse the frontmatter with tomllib. Raise ValueError on bad structure or TOML."""
    frontmatter, body = split_document(text)
    try:
        fields = tomllib.loads(frontmatter)
    except tomllib.TOMLDecodeError as error:
        raise ValueError(f"invalid TOML frontmatter: {error}") from error
    return RawDefinition(fields=fields, body=body)
