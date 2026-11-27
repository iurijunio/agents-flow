"""A small sample repository for the repo map tests."""

from pathlib import Path

from tests.skill_scripts.sample_docs import write_doc

PYPROJECT = """[project]
name = "sample"
requires-python = ">=3.13"
dependencies = [
    "httpx==0.28.1",
]

[tool.ruff]
line-length = 110
"""
MAKEFILE = """lint:
\truff check .

test:
\tpytest -q

VAR := 1
"""
WORKFLOW = """name: ci
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - name: Run pytest
        run: make test
      - run: |
          ruff format --check .
          ruff check .
"""
PACKAGE = """{
  "name": "web",
  "version": "1.0.0",
  "engines": {"node": ">=20"},
  "scripts": {
    "test": "vitest",
    "build": "vite build"
  },
  "dependencies": {
    "react": "^18.3.1"
  }
}
"""


def write_sample_repo(root: Path) -> Path:
    """Write the sample files and folders; return the root."""
    write_doc(root, "pyproject.toml", PYPROJECT)
    write_doc(root, "Makefile", MAKEFILE)
    write_doc(root, ".github/workflows/ci.yml", WORKFLOW)
    write_doc(root, "AGENTS.md", "# Agents\n")
    write_doc(root, "src/app/db/migrations/0001.sql", "select 1;\n")
    write_doc(root, "tests/test_app.py", "\n")
    write_doc(root, "node_modules/x/migrations/a.js", "\n")
    return root
