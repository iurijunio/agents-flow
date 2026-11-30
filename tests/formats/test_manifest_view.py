"""Read-only manifest view for the hooks."""

import json
from pathlib import Path

from agents_flow.config.paths import MANIFEST_FILE as CONFIG_MANIFEST_FILE
from agents_flow.formats.manifest_view import (
    MANIFEST_FILE,
    QUALITY_BASELINE_KEY,
    ManifestView,
    read_manifest_view,
)


def write_manifest(root: Path, text: str) -> None:
    path = root / MANIFEST_FILE
    path.parent.mkdir(parents=True)
    path.write_text(text, encoding="utf-8")


def test_path_matches_the_config_paths() -> None:
    assert MANIFEST_FILE == CONFIG_MANIFEST_FILE


def test_missing_manifest_gives_empty_view(tmp_path: Path) -> None:
    assert read_manifest_view(tmp_path) == ManifestView()


def test_view_reads_baseline_and_kit_files(tmp_path: Path) -> None:
    data = {QUALITY_BASELINE_KEY: "abc123", "files": {"a.md": "1", ".claude/x.json": "2"}, "other": 1}
    write_manifest(tmp_path, json.dumps(data))
    assert read_manifest_view(tmp_path) == ManifestView("abc123", frozenset({"a.md", ".claude/x.json"}))


def test_older_manifest_without_baseline_has_empty_baseline(tmp_path: Path) -> None:
    write_manifest(tmp_path, json.dumps({"files": {"a.md": "1"}}))
    assert read_manifest_view(tmp_path) == ManifestView("", frozenset({"a.md"}))


def test_bad_manifest_gives_empty_view_and_logs(tmp_path: Path, caplog) -> None:
    write_manifest(tmp_path, "{not json")
    assert read_manifest_view(tmp_path) == ManifestView()
    assert "unreadable" in caplog.text


def test_bad_shape_gives_empty_view(tmp_path: Path) -> None:
    write_manifest(tmp_path, json.dumps({QUALITY_BASELINE_KEY: 3, "files": {}}))
    assert read_manifest_view(tmp_path) == ManifestView()
    (tmp_path / MANIFEST_FILE).write_text("[]", encoding="utf-8")
    assert read_manifest_view(tmp_path) == ManifestView()
