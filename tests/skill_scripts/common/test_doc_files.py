from pathlib import Path

import pytest

from agents_flow.skill_scripts.common import doc_files
from agents_flow.skill_scripts.common.errors import UsageError


@pytest.mark.parametrize(
    "rel", ["docs/work/1-x.md", "docs/product.md", "docs/constitution.md", "docs/history.md"]
)
def test_allowed_docs_are_written_with_lf(tmp_path: Path, rel: str) -> None:
    path = tmp_path / rel
    doc_files.write_lines(tmp_path, path, ["a", "b"])
    assert path.read_bytes() == b"a\nb\n"


@pytest.mark.parametrize("rel", ["docs/design.md", "docs/work/sub/x.md", "src/a.py", "docs/../x.md"])
def test_other_paths_are_refused(tmp_path: Path, rel: str) -> None:
    with pytest.raises(doc_files.DocPathError):
        doc_files.write_lines(tmp_path, tmp_path / rel, ["a"])


def test_delete_and_read_missing(tmp_path: Path) -> None:
    path = tmp_path / "docs" / "work" / "1-x.md"
    doc_files.write_lines(tmp_path, path, ["a"])
    doc_files.delete_doc(tmp_path, path)
    assert doc_files.read_lines(path) == []
    with pytest.raises(doc_files.DocPathError):
        doc_files.delete_doc(tmp_path, tmp_path / "README.md")


def test_outside_root_and_bad_encoding_are_usage_errors(tmp_path: Path) -> None:
    with pytest.raises(doc_files.DocPathError):
        doc_files.relative_doc(tmp_path / "project", tmp_path / "other.md")
    bad = tmp_path / "docs" / "product.md"
    bad.parent.mkdir()
    bad.write_bytes(b"\xff\xfe\x00bad")
    with pytest.raises(UsageError):
        doc_files.read_lines(bad)
