"""Input and output of a tool config writer: whole kit files plus merges into shared files."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from types import MappingProxyType

from agents_flow.install.merge.prior import FIRST_INSTALL, PriorState
from agents_flow.install.merge.result import KIND_MANUAL, MergeResult, OwnedEntry
from agents_flow.permissions.rules import PermissionSet
from agents_flow.render.rendered import RenderedFile


@dataclass(frozen=True)
class ConfigRequest:
    """What a tool config writer needs: the project, the permissions, the hook Python command and
    the prior state of each shared file (project-relative path -> PriorState, from the manifest).

    With `uninstall` every merge writes no kit entry, so it removes what the kit wrote before.
    `remove` lists JSON pointers of project settings the user chose to delete from the OpenCode config.
    """

    target: Path
    permissions: PermissionSet
    python: str
    priors: Mapping[str, PriorState] = field(default_factory=lambda: MappingProxyType({}))
    uninstall: bool = False
    remove: tuple[str, ...] = ()

    def prior(self, relative: PurePosixPath) -> PriorState:
        """The prior state of one shared file; a first install when the manifest has none."""
        return self.priors.get(str(relative), FIRST_INSTALL)

    def kit(self, entries: tuple[OwnedEntry, ...]) -> tuple[OwnedEntry, ...]:
        """The kit entries to merge: none on uninstall."""
        return () if self.uninstall else entries


@dataclass(frozen=True)
class ToolOutput:
    """Whole files the kit owns (hashed by the manifest) and merges into shared files."""

    files: tuple[RenderedFile, ...] = ()
    merges: tuple[MergeResult, ...] = ()


def rendered(output: ToolOutput) -> list[RenderedFile]:
    """The files a dev install writes: whole files, then each merged file that changes.

    Manual (JSONC) files and files left to delete are not written.
    """
    merged = [
        RenderedFile(PurePosixPath(result.path), result.after)
        for result in output.merges
        if result.kind != KIND_MANUAL and result.after is not None and result.after != result.before
    ]
    return [*output.files, *merged]
