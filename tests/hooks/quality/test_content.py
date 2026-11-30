from agents_flow.hooks.quality.content import LegacyTrees, current_text, legacy_trees, old_text
from agents_flow.hooks.quality.model import Source
from tests.hooks.quality.project_repo import git


def test_no_baseline_or_no_commit_gives_empty_trees(project):
    assert legacy_trees(project.root, "") == LegacyTrees()
    assert legacy_trees(project.root, "abc123") == LegacyTrees()


def test_unknown_baseline_gives_empty_trees(project, caplog):
    project.write("a.py", "x = 1\n")
    project.commit()
    assert legacy_trees(project.root, "0" * 40) == LegacyTrees()
    assert "quality gate" in caplog.text


def test_legacy_file_reads_its_head_version(project):
    project.write("a.py", "old = 1\n")
    trees = legacy_trees(project.root, project.commit())
    project.write("a.py", "new = 1\n")
    assert old_text(project.root, trees, "a.py") == "old = 1\n"


def test_file_missing_from_baseline_or_head_is_new(project):
    project.write("a.py", "x = 1\n")
    base = project.commit()
    project.write("b.py", "y = 1\n")
    project.commit()
    git(project.root, "rm", "-q", "a.py")
    project.commit()
    project.write("a.py", "x = 2\n")
    trees = legacy_trees(project.root, base)
    assert old_text(project.root, trees, "b.py") is None
    assert old_text(project.root, trees, "a.py") is None


def test_current_text_reads_disk_or_index(project):
    project.write("a.py", "staged = 1\n")
    git(project.root, "add", "a.py")
    project.write("a.py", "disk = 1\n")
    assert current_text(project.root, "a.py", Source.WORKTREE) == "disk = 1\n"
    assert current_text(project.root, "a.py", Source.STAGED) == "staged = 1\n"
    assert current_text(project.root, "gone.py", Source.WORKTREE) is None
