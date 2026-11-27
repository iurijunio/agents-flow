from collections.abc import Callable
from pathlib import Path, PurePosixPath

import pytest

from agents_flow.definitions.loader import PARTIALS_FOLDER
from agents_flow.definitions.model import SkillFile
from agents_flow.definitions.skill_loader import SKILL_FILE, SKILLS_FOLDER, load_skill, load_skills
from agents_flow.formats.definition_error import DefinitionError
from tests.conftest import frontmatter_text

VALID = {"name": '"probe"', "description": '"Probe the code."', "partials": "[]"}


@pytest.fixture
def temp_skill(tmp_path: Path) -> Callable[[str, str], Path]:
    """Return a function that writes `skills/<folder>/SKILL.md` into a temporary kit."""
    (tmp_path / PARTIALS_FOLDER).mkdir()

    def write(folder: str, text: str) -> Path:
        path = tmp_path / SKILLS_FOLDER / folder / SKILL_FILE
        path.parent.mkdir(parents=True)
        path.write_text(text, encoding="utf-8")
        return path

    return write


def partials_of(path: Path) -> Path:
    """The partials folder of the kit that holds a `SKILL.md`."""
    return path.parent.parent.parent / PARTIALS_FOLDER


def test_fixture_skill_loads_with_its_partial(fixture_kit: Path):
    skill, _ = load_skills(fixture_kit)
    assert skill.name == "clarify"
    assert skill.description == 'Ask "question rounds" until no ambiguity is left.'
    assert skill.partials == ("envelope",)
    partial = "Return STATUS, RESULT, EVIDENCE and DECISION_NEEDED.\n"
    assert skill.body == f"Ask one round of questions.\n\n{partial}"


def test_extra_files_keep_their_line_endings(fixture_kit: Path):
    skill, _ = load_skills(fixture_kit)
    rounds = SkillFile(PurePosixPath("references/rounds.md"), "Round rules.\r\nAt most 10 questions.\r\n")
    assert skill.files == (rounds,)


def test_fixture_skill_has_scripts_and_status(fixture_kit: Path):
    plain, tracker = load_skills(fixture_kit)
    assert (plain.scripts, plain.status) == ((), None)
    assert tracker.scripts == ("work",)
    assert tracker.status == "python {skill_dir}/scripts/work.py status"


def test_name_must_equal_folder(temp_skill):
    path = temp_skill("other", frontmatter_text(**VALID))
    with pytest.raises(DefinitionError) as caught:
        load_skill(path.parent, partials_of(path))
    assert caught.value.issues == (f"{path}: name: 'probe' must equal the folder name 'other'",)


def test_unknown_key_names_file_and_key(temp_skill):
    path = temp_skill("probe", frontmatter_text(**(VALID | {"context": '"fork"'})))
    with pytest.raises(DefinitionError) as caught:
        load_skills(path.parent.parent.parent)
    assert caught.value.issues == (f"{path}: context: unknown key",)


def test_missing_skill_file_is_reported(tmp_path: Path):
    folder = tmp_path / SKILLS_FOLDER / "empty"
    folder.mkdir(parents=True)
    with pytest.raises(DefinitionError) as caught:
        load_skills(tmp_path)
    assert caught.value.issues == (f"{folder / SKILL_FILE}: file not found",)


def test_stray_file_and_bad_skill_are_both_reported(temp_skill, tmp_path: Path):
    path = temp_skill("probe", "no fences\n")
    stray = tmp_path / SKILLS_FOLDER / "notes.md"
    stray.write_text("x", encoding="utf-8")
    with pytest.raises(DefinitionError) as caught:
        load_skills(tmp_path)
    assert caught.value.issues[0] == f"{stray}: not a skill folder"
    assert caught.value.issues[1].startswith(f"{path}: file must start")


def test_extra_file_that_is_not_utf8_is_reported(temp_skill):
    path = temp_skill("probe", frontmatter_text(**VALID))
    image = path.parent / "logo.bin"
    image.write_bytes(b"\xff\xfe\xfa")
    with pytest.raises(DefinitionError) as caught:
        load_skill(path.parent, partials_of(path))
    assert caught.value.issues[0].startswith(f"{image}: ")


def test_hidden_and_cache_files_are_not_copied(temp_skill):
    path = temp_skill("probe", frontmatter_text(**VALID))
    for junk in (".DS_Store", "Thumbs.db", "__pycache__/x.pyc", ".git/config"):
        (path.parent / junk).parent.mkdir(exist_ok=True)
        (path.parent / junk).write_text("x", encoding="utf-8")
    (path.parent / "notes.md").write_text("kept", encoding="utf-8")
    skill = load_skill(path.parent, partials_of(path))
    assert skill.files == (SkillFile(PurePosixPath("notes.md"), "kept"),)


def test_symbolic_link_is_reported(temp_skill, tmp_path: Path):
    path = temp_skill("probe", frontmatter_text(**VALID))
    link = path.parent / "outside.md"
    try:
        link.symlink_to(tmp_path / "elsewhere.md")
    except OSError:
        pytest.skip("symbolic links need extra rights on this system")
    with pytest.raises(DefinitionError) as caught:
        load_skill(path.parent, partials_of(path))
    assert caught.value.issues == (f"{link}: symbolic links are not allowed in a skill folder",)


def test_kit_without_skills_folder_has_no_skills(tmp_path: Path):
    assert load_skills(tmp_path) == ()


def test_kit_file_at_a_launcher_path_is_reported(temp_skill):
    path = temp_skill("probe", frontmatter_text(**(VALID | {"scripts": '["work"]'})))
    (path.parent / "scripts").mkdir()
    (path.parent / "scripts/work.py").write_text("x", encoding="utf-8")
    with pytest.raises(DefinitionError) as caught:
        load_skill(path.parent, partials_of(path))
    assert caught.value.issues == (f"{path}: scripts/work.py clashes with the launcher of a listed script",)
