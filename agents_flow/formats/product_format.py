"""The `docs/product.md` format of the `prd` skill: sections and the feature backlog.

A feature is one `## Features` item in the form of `FORMAT_HELP`: id, name, status and the name
of its work file (or `none`). The `product` skill script and the doc format hook share it.
"""

import re
from dataclasses import dataclass, replace

from agents_flow.formats.work_file import HEADING, ITEM, section_bounds

SECTIONS = ("Problem", "Users", "Goals", "Non-goals", "Constraints", "Features")
FEATURES = "Features"
STATUSES = ("todo", "active", "done")
NO_WORK = "none"
FEATURE_ID = re.compile(r"F\d+")
FEATURE = re.compile(r"- (F\d+) (.+?) — status: (\S+) — work: (\S+)")
STATUS_HELP = "|".join(STATUSES)
FORMAT_HELP = f"`- F<n> <feature> — status: {STATUS_HELP} — work: <file or none>`"
FEATURE_NAME_CAP = 160


@dataclass(frozen=True)
class Feature:
    """One backlog line. `line` is the 1-based line of its item."""

    id: str
    name: str
    status: str
    work: str
    line: int

    def text(self) -> str:
        return f"{ITEM}{self.id} {self.name} — status: {self.status} — work: {self.work}"


def feature_items(lines: list[str]) -> list[tuple[int, int, str]]:
    """(first index, past-the-end index, joined text) of each Features item."""
    start, end = section_bounds(lines, FEATURES) or (0, 0)
    found: list[tuple[int, int, str]] = []
    for index in range(start, end):
        line = lines[index]
        if line.startswith(ITEM):
            found.append((index, index + 1, line.rstrip()))
        elif found and line.startswith(" ") and line.strip():
            first, _, text = found[-1]
            found[-1] = (first, index + 1, f"{text} {line.strip()}")
    return found


def parse_feature(text: str, line: int) -> Feature | None:
    """The feature of one item, or None when it breaks the format."""
    match = FEATURE.fullmatch(text)
    return Feature(*match.groups(), line=line) if match else None


def features(lines: list[str]) -> list[Feature]:
    """The well-formed features in file order."""
    parsed = (parse_feature(text, first + 1) for first, _, text in feature_items(lines))
    return [feature for feature in parsed if feature is not None]


def section_faults(lines: list[str]) -> list[str]:
    titles = {line.rstrip().removeprefix(HEADING) for line in lines if line.startswith(HEADING)}
    return [f"Missing section `{HEADING}{title}`." for title in SECTIONS if title not in titles]


def item_faults(lines: list[str]) -> list[str]:
    """Faults of the backlog items: none at all, bad format, bad status, repeated id."""
    found = feature_items(lines)
    if not found:
        return [f"The {FEATURES} section has no feature (add {FORMAT_HELP})."]
    faults, seen = [], set()
    for first, _, text in found:
        feature = parse_feature(text, first + 1)
        if feature is None:
            faults.append(f"line {first + 1}: bad feature line (use {FORMAT_HELP}).")
            continue
        if feature.id in seen:
            faults.append(f"line {first + 1}: {feature.id} is used twice (give it the next free id).")
        if feature.status not in STATUSES:
            faults.append(f"line {first + 1}: {feature.id} status '{feature.status}' (use {STATUS_HELP}).")
        seen.add(feature.id)
    return faults


def work_faults(feature: Feature, work_names: set[str], work_folder: str) -> list[str]:
    """An active feature needs the name of an existing work file."""
    if feature.status != "active":
        return []
    if feature.work == NO_WORK:
        return [f"line {feature.line}: {feature.id} is active without a work file (set work: <file>)."]
    if feature.work not in work_names:
        return [f"line {feature.line}: {feature.id} work file {feature.work} is not in {work_folder}/."]
    return []


def size_faults(feature: Feature) -> list[str]:
    """A feature whose name is too long to be one result a person can see or use."""
    if len(feature.name) <= FEATURE_NAME_CAP:
        return []
    return [
        f"line {feature.line}: {feature.id} is too big for one feature ({len(feature.name)} characters,"
        f" cap {FEATURE_NAME_CAP}); split it into features that each give one result a person can see"
        " or use."
    ]


def product_faults(lines: list[str], work_names: set[str], work_folder: str) -> list[str]:
    """Every format fault of the product document; `work_names` are the files in `work_folder`."""
    found = features(lines)
    linked = [fault for feature in found for fault in work_faults(feature, work_names, work_folder)]
    sized = [fault for feature in found for fault in size_faults(feature)]
    return [*section_faults(lines), *item_faults(lines), *sized, *linked]


def with_feature(lines: list[str], feature_id: str, status: str, work: str | None) -> list[str]:
    """The lines with the feature's status (and work, when given) set; LookupError when missing."""
    for first, last, text in feature_items(lines):
        feature = parse_feature(text, first + 1)
        if feature and feature.id == feature_id:
            changed = replace(feature, status=status, work=work or feature.work)
            return [*lines[:first], changed.text(), *lines[last:]]
    raise LookupError(f"feature {feature_id} is not a well-formed line in the {FEATURES} section")
