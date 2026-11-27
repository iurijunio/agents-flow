from agents_flow.config.paths import (
    config_path,
    find_project_root,
    hooks_folder,
    path_rules_folder,
    rules_path,
    state_folder,
)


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


def test_vendored_hook_paths(tmp_path):
    assert hooks_folder(tmp_path) == tmp_path / ".agents-flow" / "hooks"
    assert rules_path(tmp_path) == tmp_path / ".agents-flow" / "hooks" / "rules.toml"


def test_path_rules_folder(tmp_path):
    assert path_rules_folder(tmp_path) == tmp_path / ".agents-flow" / "rules"
