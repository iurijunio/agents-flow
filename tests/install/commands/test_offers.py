"""Found commands, migration folders and their config additions."""

from pathlib import Path

from agents_flow.config.model import DEFAULT_TEST_PATTERNS, Config
from agents_flow.install.commands.offers import Offer, accepted_additions, found_offers
from agents_flow.permissions.rules import PermissionSet
from tests.install.tool_config.rules_data import SANDBOX

NO_RULES = PermissionSet((), SANDBOX)


def project(tmp_path: Path) -> Path:
    """A project with a ruff section and two migration folders."""
    (tmp_path / "pyproject.toml").write_text("[tool.ruff]\nline-length = 100\n", encoding="utf-8")
    (tmp_path / "alembic").mkdir()
    (tmp_path / "db" / "migrations").mkdir(parents=True)
    return tmp_path


def test_offers_skip_covered_items(tmp_path: Path) -> None:
    offers = found_offers(project(tmp_path), Config(), NO_RULES)
    kinds = {(offer.kind, offer.key) for offer in offers}
    assert ("lint", "py") in kinds
    assert ("migration", "") in kinds
    config = Config(lint_commands={"py": "ruff check {path}"}, contract_paths=("alembic/**", "db/**"))
    again = found_offers(tmp_path, config, NO_RULES)
    assert not [offer for offer in again if offer.kind in ("lint", "migration")]


def test_accepted_additions_keep_default_patterns() -> None:
    accepted = [
        Offer("test", "make test", "Makefile:1"),
        Offer("lint", "ruff check {path}", "Makefile:3", "py"),
        Offer("migration", "alembic/**", "alembic/"),
    ]
    additions = accepted_additions(accepted, Config())
    patterns = additions.lists["test_patterns"]
    assert patterns[: len(DEFAULT_TEST_PATTERNS)] == DEFAULT_TEST_PATTERNS
    assert len(patterns) == len(DEFAULT_TEST_PATTERNS) + 1
    assert additions.lists["contract_paths"] == ("alembic/**",)
    assert additions.tables == {"lint": {"py": "ruff check {path}"}}


def test_label_names_where() -> None:
    offer = Offer("lint", "ruff check {path}", "Makefile:3", "py")
    assert offer.label() == "lint (py): ruff check {path} - Makefile:3"
