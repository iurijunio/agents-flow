from pathlib import Path

from agents_flow.install.plan.project_files import files_under
from tests.install.plan.files import put


def test_files_under_lists_a_folder_a_file_or_nothing(tmp_path: Path):
    put(tmp_path, "d/b.txt", "")
    put(tmp_path, "d/sub/a.txt", "")
    assert files_under(tmp_path, "d") == ["d/b.txt", "d/sub/a.txt"]
    assert files_under(tmp_path, "d/b.txt") == ["d/b.txt"]
    assert files_under(tmp_path, "none") == []
