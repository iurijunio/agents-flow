from agents_flow.hooks.project_paths import absolute, parts, relative


def test_relative_path_from_a_subfolder(tmp_path):
    (tmp_path / "src").mkdir()
    assert relative("a.py", tmp_path / "src", tmp_path) == "src/a.py"
    assert relative(str(tmp_path / "docs" / "x.md"), tmp_path, tmp_path) == "docs/x.md"


def test_path_outside_the_project_keeps_its_full_form(tmp_path):
    outside = tmp_path.parent / "other.txt"
    assert relative(str(outside), tmp_path, tmp_path) == outside.as_posix()


def test_absolute_and_parts(tmp_path):
    assert absolute("a/b.txt", tmp_path) == tmp_path / "a" / "b.txt"
    assert parts("node_modules/x/y.js") == ("node_modules", "x", "y.js")
