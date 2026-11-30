from agents_flow.install.merge.agents_md import CODEX_LIMIT_BYTES, MARKERS, merge_agents, size_warning
from agents_flow.install.merge.prior import PriorState

KIT = "# Kit rules\n\nRule one.\n"
PROJECT = "# Project\n\n- Use tabs.\n"


def test_existing_agents_md_gets_the_block_on_top_and_keeps_its_rules():
    result = merge_agents(PROJECT, KIT)
    assert result.after == f"{MARKERS.begin}\n{KIT.strip()}\n{MARKERS.end}\n\n{PROJECT}"
    assert not result.created


def test_update_replaces_the_block_and_uninstall_removes_it():
    installed = merge_agents(PROJECT, KIT).after
    updated = merge_agents(installed, "# Kit v2\n").after
    assert "Rule one." not in updated
    assert updated.endswith(PROJECT)
    assert merge_agents(updated, "").after == PROJECT


def test_moved_content_goes_below_the_block():
    result = merge_agents(None, KIT, moved="Old Claude rules.\n")
    assert result.before is None
    assert result.created
    assert result.after.endswith(f"{MARKERS.end}\n\nOld Claude rules.\n")


def test_a_created_file_left_empty_is_deleted():
    assert merge_agents(merge_agents(None, KIT).after, "", PriorState(created=True)).after is None


def test_size_warning_above_the_codex_limit():
    assert size_warning(merge_agents(None, KIT)) is None
    big = merge_agents("x" * CODEX_LIMIT_BYTES, KIT)
    assert "Codex reads only the first" in size_warning(big)
