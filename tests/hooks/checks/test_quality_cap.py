from agents_flow.hooks.checks.quality_cap import MAX_BLOCKS, capped_step
from agents_flow.hooks.events import Action


def test_blocks_up_to_cap_then_passes_silently():
    steps = [capped_step(count, "report") for count in range(MAX_BLOCKS + 1)]
    assert [step.decision.action for step in steps] == [Action.BLOCK] * MAX_BLOCKS + [Action.ALLOW]
    assert [step.count for step in steps] == [*range(1, MAX_BLOCKS + 1), 0]
    assert "list them for the user" in steps[MAX_BLOCKS - 1].decision.text
    assert steps[-1].decision.text == ""


def test_empty_report_allows_and_resets():
    step = capped_step(1, "")
    assert (step.decision.action, step.count) == (Action.ALLOW, 0)
