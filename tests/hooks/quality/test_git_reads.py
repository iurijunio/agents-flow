from agents_flow.hooks.quality.git_reads import INDEX_REVISION, file_at, has_commit, ignored, tree_files


def test_has_commit(project):
    assert not has_commit(project.root)
    project.write("a.py", "x = 1\n")
    project.commit()
    assert has_commit(project.root)


def test_tree_files_and_file_at(project):
    project.write("pkg/a.py", "x = 1\n")
    commit = project.commit()
    assert tree_files(project.root, commit) == frozenset({"pkg/a.py"})
    assert file_at(project.root, commit, "pkg/a.py") == "x = 1\n"
    assert file_at(project.root, INDEX_REVISION, "pkg/a.py") == "x = 1\n"


def test_missing_file_is_none_and_logged(project, caplog):
    assert file_at(project.root, INDEX_REVISION, "nope.py") is None
    assert "git show" in caplog.text


def test_ignored_returns_only_ignored_paths(project):
    project.write(".gitignore", "*.gen.py\n")
    assert ignored(project.root, ["a.gen.py", "b.py"]) == frozenset({"a.gen.py"})
    assert ignored(project.root, ["b.py"]) == frozenset()
    assert ignored(project.root, []) == frozenset()


def test_outside_git_gives_empty_results(tmp_path, caplog):
    assert tree_files(tmp_path, "HEAD") == frozenset()
    assert ignored(tmp_path, ["a.py"]) == frozenset()
    assert caplog.text
