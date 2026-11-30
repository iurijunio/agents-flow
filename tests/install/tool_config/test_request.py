from pathlib import PurePosixPath

from agents_flow.install.merge.prior import FIRST_INSTALL, PriorState
from agents_flow.install.merge.result import MergeResult, OwnedEntry
from agents_flow.install.tool_config.request import ConfigRequest, ToolOutput, rendered
from agents_flow.render.rendered import RenderedFile
from tests.install.tool_config.rules_data import PERMISSIONS

ENTRY = OwnedEntry("/a", 1)


def result(path, before, after, kind="json"):
    return MergeResult(path, kind, before, after, (), ())


def test_priors_default_to_a_first_install_and_uninstall_drops_kit_entries(tmp_path):
    prior = PriorState((ENTRY,))
    request = ConfigRequest(tmp_path, PERMISSIONS, "python", {"a.json": prior})
    assert request.prior(PurePosixPath("a.json")) is prior
    assert request.prior(PurePosixPath("b.json")) is FIRST_INSTALL
    assert request.kit((ENTRY,)) == (ENTRY,)
    assert ConfigRequest(tmp_path, PERMISSIONS, "python", uninstall=True).kit((ENTRY,)) == ()


def test_rendered_writes_only_changed_merges():
    whole = RenderedFile(PurePosixPath("w.txt"), "w")
    output = ToolOutput(
        files=(whole,),
        merges=(
            result("changed.json", "{}", '{"a": 1}'),
            result("same.json", "{}", "{}"),
            result("gone.json", "{}", None),
            result("manual.jsonc", "{}", "{}", kind="manual"),
        ),
    )
    assert rendered(output) == [whole, RenderedFile(PurePosixPath("changed.json"), '{"a": 1}')]
