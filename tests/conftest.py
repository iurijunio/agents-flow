"""Shared test helpers: the fixture kit, temporary kits and in-memory definitions."""

from collections.abc import Callable
from pathlib import Path

import pytest

from agents_flow.definitions.loader import AGENTS_FOLDER, PARTIALS_FOLDER
from agents_flow.definitions.model import Access, AgentDefinition, Tier

FIXTURE_KIT = Path(__file__).parent / "fixtures" / "kit"


def frontmatter_text(**fields: str) -> str:
    """Build a definition file from raw TOML values, one key per argument."""
    lines = [f"{key} = {value}" for key, value in fields.items()]
    return "+++\n" + "\n".join(lines) + "\n+++\n\nBody text.\n"


@pytest.fixture
def fixture_kit() -> Path:
    return FIXTURE_KIT


@pytest.fixture
def temp_kit(tmp_path: Path) -> Callable[[str, str], Path]:
    """Return a function that writes `agents/<stem>.md` into a temporary kit."""
    (tmp_path / AGENTS_FOLDER).mkdir()
    (tmp_path / PARTIALS_FOLDER).mkdir()

    def write(stem: str, text: str) -> Path:
        path = tmp_path / AGENTS_FOLDER / f"{stem}.md"
        path.write_text(text, encoding="utf-8")
        return path

    return write


@pytest.fixture
def make_definition() -> Callable[..., AgentDefinition]:
    """Return a factory for definitions with overridable fields."""

    def build(**overrides: object) -> AgentDefinition:
        values = {
            "name": "sample",
            "description": "Sample agent.",
            "tier": Tier.DEFAULT,
            "access": Access.EDIT,
            "partials": (),
            "body": "Do the task.\n",
        } | overrides
        values.setdefault("source", Path("kit") / AGENTS_FOLDER / f"{values['name']}.md")
        return AgentDefinition(**values)

    return build
