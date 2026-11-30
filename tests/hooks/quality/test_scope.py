import pytest

from agents_flow.hooks.quality.scope import checked_paths, is_code_path, is_skipped


@pytest.mark.parametrize("path", ["a.py", "web/App.TSX", "x.ps1", "lib/a.rs"])
def test_code_paths(path):
    assert is_code_path(path)


@pytest.mark.parametrize("path", ["README.md", "a.json", "Makefile", "a.pyc"])
def test_non_code_paths(path):
    assert not is_code_path(path)


@pytest.mark.parametrize(
    "path",
    [
        "vendor/x.go",
        "web/node_modules/a/b.js",
        "dist/app.js",
        "pkg/build/gen.py",
        ".agents-flow/runtime/run.py",
        "db/migrations/0001_init.py",
        "app/alembic/env.py",
        "prisma/schema.prisma",
    ],
)
def test_skipped_paths(path):
    assert is_skipped(path)


def test_contract_paths_are_skipped_by_glob_or_folder():
    assert is_skipped("api/schema.py", ["api/*.py"])
    assert is_skipped("proto/gen/a.py", ["proto/"])
    assert not is_skipped("src/app.py", ["api/*.py", "proto/"])


def test_checked_paths_cleans_dedupes_and_drops_kit_files():
    paths = [".\\src\\a.py", "src/a.py", "notes.md", "kit.py", "dist/b.py"]
    assert checked_paths(paths, (), frozenset({"kit.py"})) == ["src/a.py"]
