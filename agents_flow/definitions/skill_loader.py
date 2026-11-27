"""Load and validate every skill folder of a kit: `skills/<name>/SKILL.md` plus its other files."""

from pathlib import Path, PurePosixPath

from agents_flow.definitions.loader import PARTIALS_FOLDER, compose_body, read_raw, read_text, read_unchanged
from agents_flow.definitions.model import SkillDefinition, SkillFile
from agents_flow.definitions.rules import partial_path
from agents_flow.definitions.script_commands import SCRIPTS_FOLDER
from agents_flow.definitions.skill_rules import validate_skill_fields
from agents_flow.formats.definition_error import DefinitionError

SKILLS_FOLDER = "skills"
SKILL_FILE = "SKILL.md"
SKIPPED_NAMES = frozenset({"__pycache__", "Thumbs.db"})


def is_skipped(path: Path, folder: Path) -> bool:
    """Hidden files and folders (`.DS_Store`), caches and `Thumbs.db` are not copied."""
    parts = path.relative_to(folder).parts
    return path.name in SKIPPED_NAMES or any(part.startswith(".") or part in SKIPPED_NAMES for part in parts)


def check_no_links(paths: list[Path]) -> None:
    """Raise DefinitionError naming every symbolic link, which could point outside the kit."""
    links = [
        f"{path}: symbolic links are not allowed in a skill folder" for path in paths if path.is_symlink()
    ]
    if links:
        raise DefinitionError(links)


def extra_files(folder: Path) -> tuple[SkillFile, ...]:
    """Every file of the skill folder except the top `SKILL.md` and skipped files, sorted by path."""
    entries = sorted(path for path in folder.rglob("*") if not is_skipped(path, folder))
    check_no_links(entries)
    paths = [path for path in entries if path.is_file() and path != folder / SKILL_FILE]
    return tuple(
        SkillFile(PurePosixPath(path.relative_to(folder).as_posix()), read_unchanged(path)) for path in paths
    )


def check_launcher_paths(path: Path, scripts: tuple[str, ...], files: tuple[SkillFile, ...]) -> None:
    """Raise DefinitionError when a kit file sits where a generated launcher goes."""
    taken = {PurePosixPath(SCRIPTS_FOLDER, f"{name}.py") for name in scripts}
    clashes = [
        f"{path}: {file.path} clashes with the launcher of a listed script"
        for file in files
        if file.path in taken
    ]
    if clashes:
        raise DefinitionError(clashes)


def load_skill(folder: Path, partials_dir: Path) -> SkillDefinition:
    """Load one skill folder. Raise DefinitionError with every issue found."""
    path = folder / SKILL_FILE
    if not path.is_file():
        raise DefinitionError([f"{path}: file not found"])
    raw = read_raw(path)
    issues = validate_skill_fields(raw.fields, folder.name, partials_dir)
    if issues:
        raise DefinitionError([f"{path}: {issue}" for issue in issues])
    partials = tuple(raw.fields["partials"])
    texts = [read_text(partial_path(partials_dir, name)) for name in partials]
    scripts, files = tuple(raw.fields.get("scripts", ())), extra_files(folder)
    check_launcher_paths(path, scripts, files)
    return SkillDefinition(
        name=raw.fields["name"],
        description=raw.fields["description"],
        partials=partials,
        body=compose_body(raw.body, texts),
        files=files,
        source=path,
        scripts=scripts,
        status=raw.fields.get("status"),
    )


def load_skills(kit_dir: Path) -> tuple[SkillDefinition, ...]:
    """Load all skill folders of a kit; none when `skills/` is absent. Raise one DefinitionError."""
    skills_dir = kit_dir / SKILLS_FOLDER
    if not skills_dir.is_dir():
        return ()
    skills, issues = [], []
    for entry in sorted(skills_dir.iterdir()):
        if not entry.is_dir():
            issues.append(f"{entry}: not a skill folder")
            continue
        try:
            skills.append(load_skill(entry, kit_dir / PARTIALS_FOLDER))
        except DefinitionError as error:
            issues.extend(error.issues)
    if issues:
        raise DefinitionError(issues)
    return tuple(skills)
