import pytest

from agents_flow.install.merge.pointer import assign, blocking_parent, lookup, parts, pointer_of, remove
from agents_flow.install.merge.result import MergeError


def test_tokens_are_escaped_both_ways():
    assert parts("/a~1b/c~0d") == ["a/b", "c~d"]
    assert pointer_of(["a/b", "c~d"]) == "/a~1b/c~0d"
    assert parts("") == []


def test_a_pointer_must_start_with_a_slash():
    with pytest.raises(MergeError, match="must start"):
        parts("a/b")


def test_assign_makes_parents_and_lookup_finds_values():
    document: dict = {}
    assign(document, "/a/b", 1)
    assert document == {"a": {"b": 1}}
    assert lookup(document, "/a/b") == (True, 1)
    assert lookup(document, "/a/c") == (False, None)
    assert lookup(document, "/x/y") == (False, None)
    assert lookup(document, "") == (True, document)


def test_a_value_on_the_path_must_be_an_object():
    with pytest.raises(MergeError, match="'/a' must be an object"):
        assign({"a": [1]}, "/a/b", 1)


def test_remove_prunes_parents_left_empty():
    document = {"a": {"b": {"c": 1}}, "d": 2}
    remove(document, "/a/b/c")
    assert document == {"d": 2}
    remove(document, "/d")
    remove(document, "/missing/key")
    assert document == {}


def test_blocking_parent_and_tolerant_reads():
    document = {"a": True}
    assert blocking_parent(document, "/a/b/c") == "/a"
    assert blocking_parent(document, "/x/y") is None
    assert lookup(document, "/a/b") == (False, None)
    remove(document, "/a/b")
    assert document == {"a": True}
