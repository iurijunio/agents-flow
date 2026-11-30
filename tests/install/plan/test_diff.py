from agents_flow.install.plan.diff import short_diff


def test_short_diff_names_both_sides_and_the_change():
    diff = short_diff("a.md", "one\ntwo\n", "one\nthree\n")
    assert diff.startswith("--- a/a.md\n+++ b/a.md\n")
    assert "-two\n+three\n" in diff


def test_short_diff_of_a_new_file_starts_at_dev_null():
    assert short_diff("a.md", None, "x\n").startswith("--- /dev/null\n+++ b/a.md\n")


def test_short_diff_cuts_long_diffs_and_counts_the_rest():
    after = "".join(f"line {number}\n" for number in range(50))
    limit = 10
    lines = short_diff("a.md", None, after, limit=limit).splitlines()
    assert len(lines) == limit + 1
    assert lines[-1] == "... 43 more lines"


def test_short_diff_lines_end_with_lf_for_crlf_files():
    assert "\r" not in short_diff("a.md", "a\r\n", "b\r\n")
