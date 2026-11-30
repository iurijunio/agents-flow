from pathlib import Path, PurePosixPath

from agents_flow.config.paths import RULES_COPY
from agents_flow.install.dev_install import package_folder
from agents_flow.install.vendor import (
    ENTRY_SCRIPT,
    QUALITY_ENTRY,
    imported_modules,
    module_file,
    vendor_files,
    vendored_modules,
    with_packages,
)
from tests.hooks.conftest import RULES_FIXTURE

SOURCE = package_folder()


def relative_names(paths: list[Path]) -> set[str]:
    return {path.relative_to(SOURCE).as_posix() for path in paths}


def test_module_file_finds_modules_and_packages():
    assert module_file(SOURCE, "agents_flow.hooks.runner") == SOURCE / "hooks" / "runner.py"
    assert module_file(SOURCE, "agents_flow.hooks") == SOURCE / "hooks" / "__init__.py"
    assert module_file(SOURCE, "agents_flow.hooks.events.Decision") is None
    assert module_file(SOURCE, "json") is None


def test_imported_modules_reads_absolute_imports(tmp_path):
    path = tmp_path / "m.py"
    path.write_text("import json\nfrom a.b import c, d\nfrom . import x\n", encoding="utf-8")
    assert imported_modules(path) == {"json", "a.b", "a.b.c", "a.b.d"}


def test_with_packages_adds_parent_inits():
    found = with_packages(SOURCE, {SOURCE / "hooks" / "guards" / "brief_guard.py"})
    assert relative_names(sorted(found)) == {
        "__init__.py",
        "hooks/__init__.py",
        "hooks/guards/__init__.py",
        "hooks/guards/brief_guard.py",
    }


def test_vendored_modules_follow_imports_out_of_the_root_packages():
    names = relative_names(vendored_modules(SOURCE))
    assert {"hooks/runner.py", "config/store.py", "permissions/rules.py", "formats/basic_strings.py"} <= names
    assert "cli.py" not in names
    assert "skill_scripts/work.py" in names
    assert not any(name.startswith(("install/", "render/", "definitions/")) for name in names)


def test_vendor_files_add_the_entry_script_and_rules():
    files = {file.path: file.content for file in vendor_files(SOURCE, RULES_FIXTURE)}
    assert "from agents_flow.hooks.runner import main" in files[ENTRY_SCRIPT]
    assert files[RULES_COPY] == RULES_FIXTURE.read_text(encoding="utf-8")
    assert PurePosixPath(".agents-flow/runtime/agents_flow/hooks/runner.py") in files


def test_vendor_files_add_the_quality_entry():
    files = {file.path: file.content for file in vendor_files(SOURCE, RULES_FIXTURE)}
    assert "from agents_flow.hooks.quality.cli import main" in files[QUALITY_ENTRY]
