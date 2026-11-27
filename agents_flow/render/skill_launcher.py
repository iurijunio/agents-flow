"""Launcher `<skill folder>/scripts/<name>.py`: runs the vendored `agents_flow.skill_scripts.<name>`.

The launcher holds no logic. It finds the project root four folders up
(scripts -> skill -> skills -> .claude or .agents -> project), puts the vendored package first on
`sys.path` and calls `main(argv, root)`.
"""

from pathlib import PurePosixPath

from agents_flow.config.paths import DATA_FOLDER, HOOKS_FOLDER
from agents_flow.definitions.model import SkillDefinition
from agents_flow.definitions.script_commands import SCRIPTS_FOLDER
from agents_flow.definitions.skill_loader import SKILL_FILE, SKILLS_FOLDER
from agents_flow.render.rendered import RenderedFile, notice
from agents_flow.render.serialize import hash_comment

ROOT_DEPTH = 4
TEMPLATE = '''{comment}
"""Run the agents-flow skill script `{script}`. Usage: python <this file> --help."""

import importlib
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[{depth}]
sys.path.insert(0, str(root / "{data}" / "{hooks}"))
script = importlib.import_module("agents_flow.skill_scripts.{script}")
sys.exit(script.main(sys.argv[1:], root))
'''


def launcher_text(skill: SkillDefinition, script: str) -> str:
    """Python source of the launcher of `script` in `skill`."""
    comment = hash_comment(notice(f"{SKILLS_FOLDER}/{skill.name}/{SKILL_FILE}"))
    return TEMPLATE.format(
        comment=comment, script=script, depth=ROOT_DEPTH, data=DATA_FOLDER, hooks=HOOKS_FOLDER
    )


def launchers(skill: SkillDefinition, skill_folder: PurePosixPath) -> list[RenderedFile]:
    """One launcher per script of the skill, in `skill_folder/scripts/`."""
    return [
        RenderedFile(skill_folder / SCRIPTS_FOLDER / f"{script}.py", launcher_text(skill, script))
        for script in skill.scripts
    ]
