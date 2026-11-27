from agents_flow.config.paths import (
    HISTORY_DOC,
    PRODUCT_DOC,
    RUNTIME_FOLDER,
    WORK_FOLDER,
    active_work_files,
    config_path,
    find_project_root,
    is_work_file,
    path_rules_folder,
    rules_path,
    state_folder,
)
from tests.formats.work_text import write_work


def test_root_is_the_nearest_marked_folder(tmp_path):
    (tmp_path / ".git").mkdir()
    nested = tmp_path / "a" / "b"
    nested.mkdir(parents=True)
    assert find_project_root(nested) == tmp_path.resolve()


def test_agents_flow_folder_wins_over_an_outer_git(tmp_path):
    (tmp_path / ".git").mkdir()
    inner = tmp_path / "inner"
    (inner / ".agents-flow").mkdir(parents=True)
    assert find_project_root(inner) == inner.resolve()


def test_paths_inside_the_data_folder(tmp_path):
    assert config_path(tmp_path) == tmp_path / ".agents-flow" / "config.toml"
    assert state_folder(tmp_path) == tmp_path / ".agents-flow" / "state"


def test_runtime_and_rules_copy_paths(tmp_path):
    assert tmp_path / RUNTIME_FOLDER == tmp_path / ".agents-flow" / "runtime"
    assert rules_path(tmp_path) == tmp_path / ".agents-flow" / "rules.toml"


def test_path_rules_folder(tmp_path):
    assert path_rules_folder(tmp_path) == tmp_path / ".agents-flow" / "rules"


def test_doc_paths_are_posix_and_under_docs():
    assert (WORK_FOLDER.as_posix(), HISTORY_DOC.as_posix()) == ("docs/work", "docs/history.md")
    assert PRODUCT_DOC.as_posix() == "docs/product.md"


def test_active_work_files_are_sorted(tmp_path):
    write_work(tmp_path, "b.md")
    write_work(tmp_path, "a.md")
    assert [path.name for path in active_work_files(tmp_path)] == ["a.md", "b.md"]


def test_missing_work_folder_gives_no_files(tmp_path):
    assert active_work_files(tmp_path) == []


def test_is_work_file():
    assert is_work_file("docs/work/1-a.md")
    assert not is_work_file("docs/work/sub/1-a.md")
    assert not is_work_file("docs/product.md")
