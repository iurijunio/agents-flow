"""A sample work file in the D3 format, and a helper that writes it into a project."""

from pathlib import Path

WORK = """# Stage 9 - sample

## Goal
Ship the sample
feature.

## Tasks
- [x] T1 - Done task: files.
- [ ] T2 - Open task: `a.py`,
  `b.py`.
- [ ] T3 - Last task

## Ledger
- 2026-11-25: first entry.
- 2026-11-26 10:30: second entry,
  see a.py:12:30.
"""


def write_work(root: Path, name: str = "9-sample.md", text: str = WORK) -> Path:
    folder = root / "docs" / "work"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return path


D3_WORK = """# Stage 9 - valid

## Goal
Ship the valid sample.
Mode: autonomous

## Decisions
- One decision.

## Spec
```gherkin
Feature: Sample
  Scenario: Works
    Given a project
    When it runs
    Then it passes
```

## Tasks
- [x] T1 - Done task.
- [ ] T2 - Open task.
- [!] T3 - Blocked task — parked: needs a D2 decision.

## Ledger
- 2026-11-26 created.
"""
