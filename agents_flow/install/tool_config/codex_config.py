"""Codex: sandbox and approval keys in the project's `.codex/config.toml`.

The kit keys go to a marker block at the top; top-level keys must come before any table, so the
block uses a dotted key for `sandbox_workspace_write`, unless the project declares that table, in
which case the key goes inside it (`merge/toml_merge.py`). A project value that differs is a
conflict. Codex reads a project config only after the user trusts the project.
"""

from pathlib import PurePosixPath

from agents_flow.install.merge.markers import Markers
from agents_flow.install.merge.result import MergeResult, OwnedEntry
from agents_flow.install.merge.toml_merge import TomlMerge, merge_toml
from agents_flow.install.tool_config.request import ConfigRequest
from agents_flow.install.writer import read_project_text
from agents_flow.permissions.tables import Sandbox, SandboxMode

CONFIG_FILE = PurePosixPath(".codex/config.toml")
BEGIN = "# agents-flow: begin (generated from kit/permissions/rules.toml; do not edit)"
END = "# agents-flow: end"
MARKERS = Markers(str(CONFIG_FILE), BEGIN, END)
SANDBOX_MODES = {SandboxMode.WORKSPACE: "workspace-write"}


def kit_entries(sandbox: Sandbox) -> tuple[OwnedEntry, ...]:
    """The kit keys: sandbox mode, approval policy and the workspace network switch."""
    return (
        OwnedEntry("/sandbox_mode", SANDBOX_MODES[sandbox.mode]),
        OwnedEntry("/approval_policy", "on-request"),
        OwnedEntry("/sandbox_workspace_write/network_access", sandbox.network),
    )


def config_merge(request: ConfigRequest) -> MergeResult:
    """The project config merge. Raise MergeError on a file that cannot be merged."""
    return merge_toml(
        TomlMerge(
            path=str(CONFIG_FILE),
            before=read_project_text(request.target, CONFIG_FILE),
            entries=request.kit(kit_entries(request.permissions.sandbox)),
            markers=MARKERS,
            prior=request.prior(CONFIG_FILE),
        )
    )
