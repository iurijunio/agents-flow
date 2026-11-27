import re
from pathlib import Path

from agents_flow.skill_scripts.repo import file_scan
from tests.skill_scripts.sample_docs import write_doc


def test_is_skipped() -> None:
    assert file_scan.is_skipped(".git") and file_scan.is_skipped("node_modules")
    assert not file_scan.is_skipped("src")


def test_unreadable_file_gives_no_lines(tmp_path: Path) -> None:
    (tmp_path / "bin.txt").write_bytes(b"\xff\xfe\x00bad")
    assert file_scan.numbered_lines(tmp_path, "bin.txt") == []
    assert file_scan.numbered_lines(tmp_path, "missing.txt") == []


def test_matches_and_files_like(tmp_path: Path) -> None:
    write_doc(tmp_path, "requirements.txt", "a==1\nb\n")
    write_doc(tmp_path, "requirements-dev.txt", "c==2\n")
    assert file_scan.files_like(tmp_path, "requirements*.txt") == ["requirements-dev.txt", "requirements.txt"]
    found = [
        (number, match.group(0))
        for number, match in file_scan.line_matches(tmp_path, "requirements.txt", re.compile("=="))
    ]
    assert found == [(1, "==")]
