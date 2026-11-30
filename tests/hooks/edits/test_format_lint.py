from agents_flow.hooks.edits.format_lint import problem_lines


def test_problem_lines_fall_back_to_all_lines(tmp_path):
    assert problem_lines("\nbad thing\n", tmp_path / "a.py") == ["bad thing"]
