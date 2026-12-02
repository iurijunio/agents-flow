from agents_flow.formats.work_format import work_file_faults
from tests.formats.work_text import D3_WORK

LINES = D3_WORK.splitlines()
BAD_MARKER = "Bad task marker (use `- [ ] T<n>`, `- [x] T<n>`, `- [!] T<n>`)"


def replaced(old: str, new: str) -> list[str]:
    assert old in D3_WORK
    return D3_WORK.replace(old, new).splitlines()


def test_valid_work_file_has_no_fault() -> None:
    assert work_file_faults(LINES) == []


def test_acceptance_may_replace_spec() -> None:
    assert work_file_faults(replaced("## Spec", "## Acceptance")) == []


def test_missing_sections_are_each_listed() -> None:
    faults = work_file_faults(replaced("## Decisions\n- One decision.\n", ""))
    assert faults == ["Missing section `## Decisions`."]
    no_spec = work_file_faults(replaced("## Spec", "## Other"))
    assert "Missing section `## Spec` (or `## Acceptance`)." in no_spec


def test_spec_without_scenario() -> None:
    faults = work_file_faults(replaced("  Scenario: Works\n", ""))
    assert faults == ["The spec has no Gherkin `Scenario:`."]


def test_scenario_without_a_step() -> None:
    assert work_file_faults(replaced("    Then it passes\n", "")) == ["Scenario 'Works' has no Then step."]


def test_bad_task_markers() -> None:
    faults = work_file_faults(replaced("- [x] T1", "- [X] T1"))
    assert faults == [f"{BAD_MARKER}: - [X] T1 - Done task."]
    faults = work_file_faults(replaced(" — parked: needs a D2 decision", ""))
    assert faults == ["Parked task without `— parked: <reason>`: - [!] T3 - Blocked task."]


def test_hyphen_parked_marker_is_accepted() -> None:
    assert work_file_faults(replaced("— parked:", "-- parked:")) == []


def test_empty_tasks_and_ledger() -> None:
    lines = replaced("- 2026-11-26 created.\n", "")
    assert work_file_faults(lines) == ["The Ledger section has no entry."]
    without_tasks = [line for line in LINES if not line.startswith("- [")]
    assert work_file_faults(without_tasks) == ["The Tasks section has no task."]


def test_mode_line_faults() -> None:
    assert work_file_faults(replaced("Mode: autonomous", "Mode: fast")) == [
        "Bad mode line (only `Mode: autonomous`): Mode: fast"
    ]
    moved = [*replaced("Mode: autonomous\n", ""), "Mode: autonomous"]
    assert work_file_faults(moved) == ["`Mode: autonomous` must stand under `## Goal`."]


def test_mode_text_inside_a_code_fence_is_not_a_mode_line() -> None:
    assert work_file_faults(replaced("Feature: Sample", "Feature: Sample\n  Mode: fast")) == []


def test_more_tasks_than_the_cap() -> None:
    def with_tasks(last: int) -> list[str]:
        extra = "".join(f"- [ ] T{number} - More.\n" for number in range(4, last + 1))
        return replaced("\n## Ledger", extra + "\n## Ledger")

    assert work_file_faults(with_tasks(9)) == [
        "9 tasks (cap 8): split the work into features that each give one result a person can see or use."
    ]
    assert work_file_faults(with_tasks(8)) == []
