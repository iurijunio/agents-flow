"""Read-only view of the install manifest for the vendored hooks.

`install/manifest.py` stays the only writer; the hooks cannot import `install/`, so they read the
few keys they need here. The key names live here and the writer uses them.
"""

import json
import logging
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

# Same path as `config/paths.py` MANIFEST_FILE (a test keeps them equal); `formats` imports no
# other agents_flow package.
MANIFEST_FILE = PurePosixPath(".agents-flow", "manifest.json")
QUALITY_BASELINE_KEY = "quality_baseline"
PRE_COMMIT_KEY = "pre_commit"
FILES_KEY = "files"
LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class ManifestView:
    """The manifest keys the hooks read. An empty baseline means every file is new."""

    quality_baseline: str = ""
    kit_files: frozenset[str] = frozenset()


def read_manifest_view(root: Path) -> ManifestView:
    """The project's manifest view; a missing or bad manifest gives an empty view (logged)."""
    path = root / MANIFEST_FILE
    if not path.is_file():
        return ManifestView()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        LOGGER.warning("agents-flow: manifest %s unreadable: %s", path, error)
        return ManifestView()
    return view_from_data(data, path)


def view_from_data(data: object, path: Path) -> ManifestView:
    """Pick the view keys out of parsed manifest data; a bad shape gives an empty view (logged)."""
    if not isinstance(data, dict):
        LOGGER.warning("agents-flow: manifest %s is not a JSON object", path)
        return ManifestView()
    baseline = data.get(QUALITY_BASELINE_KEY, "")
    files = data.get(FILES_KEY, {})
    if not isinstance(baseline, str) or not isinstance(files, dict):
        LOGGER.warning("agents-flow: manifest %s has a bad %s or %s", path, QUALITY_BASELINE_KEY, FILES_KEY)
        return ManifestView()
    return ManifestView(baseline, frozenset(str(key) for key in files))
