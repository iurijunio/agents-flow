from agents_flow.formats.migration_paths import is_migration_path, matches_contract


def test_migration_folders_and_schema_files():
    assert is_migration_path("db/migrations/0001.py")
    assert is_migration_path("app/alembic/env.py")
    assert is_migration_path("prisma/schema.prisma")
    assert not is_migration_path("src/migrator.py")


def test_contract_patterns_match_globs_and_folders():
    assert matches_contract("api/schema.py", ["api/*.py"])
    assert matches_contract("proto/gen/a.py", ["proto/"])
    assert not matches_contract("src/app.py", ["api/*.py", "proto/"])
