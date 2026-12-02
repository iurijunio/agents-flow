from agents_flow.formats import product_format
from tests.skill_scripts.sample_docs import PRODUCT

LINES = PRODUCT.splitlines()
WORK = "docs/work"


def test_features_parse_with_line_numbers() -> None:
    found = product_format.features(LINES)
    assert [(item.id, item.status, item.work, item.line) for item in found] == [
        ("F1", "done", "none", 13),
        ("F2", "todo", "none", 14),
    ]


def test_wrapped_feature_is_joined() -> None:
    lines = ["## Features", "- F1 Long name — status: todo", "  — work: none"]
    assert product_format.features(lines)[0].name == "Long name"


def test_valid_document_has_no_faults() -> None:
    assert product_format.product_faults(LINES, set(), WORK) == []


def test_active_feature_needs_existing_work_file() -> None:
    lines = product_format.with_feature(LINES, "F2", "active", "x.md")
    faults = product_format.product_faults(lines, set(), WORK)
    assert faults == ["line 14: F2 work file x.md is not in docs/work/."]
    assert product_format.product_faults(lines, {"x.md"}, WORK) == []


def test_bad_line_and_repeated_id() -> None:
    lines = [*LINES, "- F2 Again — status: done — work: none", "- bad"]
    faults = product_format.product_faults(lines, set(), WORK)
    assert any("F2 is used twice" in fault for fault in faults)
    assert any("line 16: bad feature line" in fault for fault in faults)


def test_with_feature_keeps_work_when_not_given() -> None:
    lines = product_format.with_feature(LINES, "F1", "todo", None)
    assert "- F1 Login — status: todo — work: none" in lines


def test_feature_name_over_the_cap_is_too_big() -> None:
    name = "x" * (product_format.FEATURE_NAME_CAP + 1)
    lines = [*LINES, f"- F3 {name} — status: todo — work: none"]
    faults = product_format.product_faults(lines, set(), WORK)
    assert faults == [
        f"line 15: F3 is too big for one feature ({len(name)} characters, cap 160); split it into"
        " features that each give one result a person can see or use."
    ]
    fits = [*LINES, f"- F3 {name[1:]} — status: todo — work: none"]
    assert product_format.product_faults(fits, set(), WORK) == []
