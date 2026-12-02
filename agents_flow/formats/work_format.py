"""The work file format rules. The markers they use live in `work_file.py`.

Required sections: Goal, Decisions, Spec or Acceptance, Tasks, Ledger. The spec holds at least
one Gherkin scenario, each with Given, When and Then steps. Each task starts with a task marker
and an id `T<n>`; a parked task ends with the parked reason (an em dash or hyphens before
`parked:`). A work file has at most `TASK_CAP` tasks. A mode line is `Mode: autonomous` and
stands under `## Goal`; lines inside code fences are not mode lines. The ledger has at least one
entry.
"""

import re

from agents_flow.formats.work_file import (
    AUTONOMOUS_MODE,
    GOAL,
    HEADING,
    LEDGER,
    PARKED_LABEL,
    PARKED_REASON,
    PARKED_TASK,
    TASK_MARKERS,
    TASKS,
    is_mode_line,
    items,
    section,
    section_bounds,
)

REQUIRED_SECTIONS = (GOAL, "Decisions", TASKS, LEDGER)
SPEC_SECTIONS = ("Spec", "Acceptance")
TASK_ITEM = re.compile("(?:" + "|".join(re.escape(marker) for marker in TASK_MARKERS) + r")T\d+\b")
PARKED_REASON_TEXT = re.compile(r"\s[—-]+\s*" + re.escape(PARKED_LABEL) + r"\s*\S")
SCENARIO = re.compile(r"Scenario(?: Outline)?:\s*(.*)")
STEP_WORDS = ("Given", "When", "Then")
CODE_FENCE = "```"
QUOTE_CAP = 60
TASK_CAP = 8
MARKER_HELP = ", ".join(f"`{marker}T<n>`" for marker in TASK_MARKERS)


def section_faults(lines: list[str]) -> list[str]:
    """One fault per missing section."""
    titles = {line.rstrip().removeprefix(HEADING) for line in lines if line.startswith(HEADING)}
    faults = [f"Missing section `{HEADING}{title}`." for title in REQUIRED_SECTIONS if title not in titles]
    if not titles & set(SPEC_SECTIONS):
        faults.append(f"Missing section `{HEADING}{SPEC_SECTIONS[0]}` (or `{HEADING}{SPEC_SECTIONS[1]}`).")
    return faults


def scenarios(lines: list[str]) -> list[tuple[str, set[str]]]:
    """Each scenario of the spec with the step words it uses."""
    found: list[tuple[str, set[str]]] = []
    for line in lines:
        text = line.strip()
        if match := SCENARIO.match(text):
            found.append((match.group(1).strip(), set()))
        elif found and text.split(" ", 1)[0] in STEP_WORDS:
            found[-1][1].add(text.split(" ", 1)[0])
    return found


def spec_faults(lines: list[str]) -> list[str]:
    """Faults of the Gherkin spec: no scenario, or a scenario without Given, When or Then."""
    spec = [line for title in SPEC_SECTIONS for line in section(lines, title)]
    found = scenarios(spec)
    if not found:
        return ["The spec has no Gherkin `Scenario:`."]
    return [
        f"Scenario '{name}' has no {word} step."
        for name, words in found
        for word in STEP_WORDS
        if word not in words
    ]


def task_faults(lines: list[str]) -> list[str]:
    """Faults of the task list: none at all, a bad marker, or a parked task without a reason."""
    tasks = items(section(lines, TASKS))
    if not tasks:
        return [f"The {TASKS} section has no task."]
    faults = []
    if len(tasks) > TASK_CAP:
        faults.append(
            f"{len(tasks)} tasks (cap {TASK_CAP}): split the work into features that each give one"
            " result a person can see or use."
        )
    for task in tasks:
        if not TASK_ITEM.match(task):
            faults.append(f"Bad task marker (use {MARKER_HELP}): {task[:QUOTE_CAP]}")
        elif task.startswith(PARKED_TASK) and not PARKED_REASON_TEXT.search(task):
            faults.append(f"Parked task without `{PARKED_REASON} <reason>`: {task[:QUOTE_CAP]}")
    return faults


def ledger_faults(lines: list[str]) -> list[str]:
    """A fault when the ledger has no entry."""
    return [] if items(section(lines, LEDGER)) else [f"The {LEDGER} section has no entry."]


def mode_line_indexes(lines: list[str]) -> list[int]:
    """Indexes of the mode lines outside code fences."""
    indexes, fenced = [], False
    for index, line in enumerate(lines):
        if line.strip().startswith(CODE_FENCE):
            fenced = not fenced
        elif not fenced and is_mode_line(line):
            indexes.append(index)
    return indexes


def mode_faults(lines: list[str]) -> list[str]:
    """Faults of mode lines: an unknown mode, or a mode line outside the goal section."""
    start, end = section_bounds(lines, GOAL) or (0, 0)
    faults = []
    for index in mode_line_indexes(lines):
        text = lines[index].strip()
        if text != AUTONOMOUS_MODE:
            faults.append(f"Bad mode line (only `{AUTONOMOUS_MODE}`): {text[:QUOTE_CAP]}")
        elif not start <= index < end:
            faults.append(f"`{AUTONOMOUS_MODE}` must stand under `{HEADING}{GOAL}`.")
    return faults


def work_file_faults(lines: list[str]) -> list[str]:
    """Every format fault of a work file; empty when the file follows the format."""
    return [
        *section_faults(lines),
        *spec_faults(lines),
        *task_faults(lines),
        *ledger_faults(lines),
        *mode_faults(lines),
    ]
