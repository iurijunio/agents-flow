import pytest

from agents_flow.formats.path_globs import is_valid_glob, matches, split_globs


@pytest.mark.parametrize(
    ("path", "glob"),
    [
        ("db/migrations/0002.sql", "**/migrations/**"),
        ("migrations/0001.sql", "**/migrations/**"),
        ("src/db/user.py", "src/db/**"),
        ("src/db/deep/user.py", "src/db/**"),
        (".env", ".env"),
        (".env.local", ".env.*"),
        ("keys/a/server.pem", "**/*.pem"),
        ("server.pem", "**/*.pem"),
        ("tests/test_a.py", "{tests,test}/**"),
        ("src/a.ts", "src/*.{ts,tsx}"),
        ("./docs/work/s1.md", "docs/work/**"),
    ],
)
def test_matching_paths(path, glob):
    assert matches(path, [glob])


@pytest.mark.parametrize(
    ("path", "glob"),
    [
        ("src/a/.env", ".env"),
        ("src/db/user.py", "src/*"),
        (".env.example", ".env"),
        ("src/dbx/user.py", "src/db/**"),
        ("src/a.js", "src/*.{ts,tsx}"),
    ],
)
def test_other_paths(path, glob):
    assert not matches(path, [glob])


def test_any_glob_of_the_list_matches():
    assert matches("b.py", ["a.py", "b.py"])
    assert not matches("c.py", ["a.py", "b.py"])


@pytest.mark.parametrize("glob", ["**/*.pem", "src/**", "*.{ts,tsx}", ".env.*", "**"])
def test_valid_globs(glob):
    assert is_valid_glob(glob)


@pytest.mark.parametrize(
    "glob", ["", "/abs/**", "a?.py", "[ab].py", "a\\b", "src/**.py", "{a}", "{a,{b,c}}", "a{", "a//b"]
)
def test_invalid_globs(glob):
    assert not is_valid_glob(glob)


def test_invalid_glob_matches_nothing():
    assert not matches("a1.py", ["a?.py"])


def test_split_keeps_commas_in_braces():
    assert split_globs("src/db/**, {a,b}/*.py ,") == ("src/db/**", "{a,b}/*.py")
