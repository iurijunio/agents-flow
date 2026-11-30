from pathlib import Path, PurePosixPath

import pytest

from agents_flow.install.writer import ProjectFileError, read_project_text, resolve_inside, write_files
from agents_flow.render.rendered import RenderedFile


def test_write_files_creates_folders_and_lf_files(tmp_path: Path):
    files = [RenderedFile(PurePosixPath(".claude/agents/a.md"), "line one\nline two\n")]
    written = write_files(tmp_path, files)
    assert written == [(tmp_path / ".claude/agents/a.md").resolve()]
    assert written[0].read_bytes() == b"line one\nline two\n"


@pytest.mark.parametrize("relative", ["../outside.md", ".", "a/../../outside.md"])
def test_resolve_inside_rejects_paths_outside_target(tmp_path: Path, relative: str):
    with pytest.raises(ValueError, match="outside the target"):
        resolve_inside(tmp_path, PurePosixPath(relative))


def test_write_files_writes_nothing_when_one_path_is_bad(tmp_path: Path):
    target = tmp_path / "target"
    files = [
        RenderedFile(PurePosixPath("good.md"), "x"),
        RenderedFile(PurePosixPath("../bad.md"), "x"),
    ]
    with pytest.raises(ValueError, match="outside the target"):
        write_files(target, files)
    assert not (target / "good.md").exists()


def test_read_project_text_keeps_crlf_and_bom(tmp_path: Path):
    (tmp_path / "a.json").write_bytes(b"\xef\xbb\xbf{}\r\n")
    assert read_project_text(tmp_path, "a.json") == "﻿{}\r\n"
    assert read_project_text(tmp_path, "missing.json") is None


def test_read_project_text_names_a_file_that_is_not_utf8(tmp_path: Path):
    (tmp_path / "a.json").write_bytes(b"\xff")
    with pytest.raises(ProjectFileError, match=r"a\.json"):
        read_project_text(tmp_path, "a.json")


def test_read_project_text_refuses_paths_outside_the_target(tmp_path: Path):
    with pytest.raises(ValueError, match="outside the target"):
        read_project_text(tmp_path, "../x")
