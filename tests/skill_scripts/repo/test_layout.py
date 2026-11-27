from pathlib import Path

from agents_flow.skill_scripts.repo import layout
from tests.skill_scripts.repo.sample_repo import write_sample_repo
from tests.skill_scripts.sample_docs import write_doc


def test_top_folders_skip_hidden_and_dependencies(tmp_path: Path) -> None:
    assert layout.top_folders(write_sample_repo(tmp_path)) == ["src/", "tests/"]


def test_rule_files(tmp_path: Path) -> None:
    write_doc(tmp_path, ".eslintrc.json", "{}\n")
    write_doc(tmp_path, "docs/constitution.md", "# Constitution\n")
    assert layout.rule_files(write_sample_repo(tmp_path)) == [
        ".eslintrc.json",
        "AGENTS.md",
        "docs/constitution.md",
    ]


def test_migration_folders_respect_depth(tmp_path: Path) -> None:
    write_doc(tmp_path, "alembic/env.py", "\n")
    write_doc(tmp_path, "a/b/c/d/migrations/x.sql", "\n")
    assert layout.migration_folders(write_sample_repo(tmp_path)) == ["alembic/", "src/app/db/migrations/"]
