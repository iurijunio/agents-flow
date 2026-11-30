import pytest

from agents_flow.install.plan.actions import (
    CHANGE,
    CONFLICT,
    CREATE,
    REMOVE,
    SKIP,
    Action,
    Plan,
    check_unique_paths,
    file_action,
)


@pytest.mark.parametrize(
    ("before", "after", "kind"),
    [(None, "a\n", CREATE), ("a\n", "b\n", CHANGE), ("a\n", "a\n", SKIP), ("a\n", None, REMOVE)],
)
def test_file_action_kind_follows_the_texts(before, after, kind):
    action = file_action("f.md", before, after)
    assert action.kind == kind
    assert bool(action.diff) == (kind != SKIP)
    assert action.writes == (kind != SKIP)


def test_plan_filters_by_kind_and_reports_writes():
    plan = Plan((Action(SKIP, "a"), Action(CONFLICT, "b")))
    assert plan.of_kind(CONFLICT) == (Action(CONFLICT, "b"),)
    assert not plan.writes_anything


def test_check_unique_paths_allows_conflict_reports_on_a_merged_file():
    check_unique_paths([Action(CHANGE, "s.json"), Action(CONFLICT, "s.json", pointer="/a")])
    with pytest.raises(ValueError, match="two plan actions"):
        check_unique_paths([Action(CHANGE, "s.json"), Action(SKIP, "s.json")])
