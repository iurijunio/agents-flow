"""Sample docs for the skill script tests and a helper that writes them into a project."""

from pathlib import Path

WORK = """# Stage 9 — sample

## Goal
Ship the sample feature.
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
- [x] T1 — Done task.
- [ ] T2 — Open task: `a.py`,
  `b.py`.
- [!] T3 — Blocked task — parked: needs a D2 decision.

## Ledger
- 2026-11-26 created.
"""

PRODUCT = """# Sample product
## Problem
People lose time.
## Users
- Developers: speed
## Goals
- Save time
## Non-goals
- Billing
## Constraints
- Python 3.13
## Features
- F1 Login — status: done — work: none
- F2 Reports — status: todo — work: none
"""

CONSTITUTION = """# Constitution
- **C1** Keep the domain pure — check: import scan
- **C2** Use migrations for schema changes — check: review — paths: src/db/**
- **C3** Pin every dependency — check: pyproject review
"""


def write_doc(root: Path, rel: str, text: str) -> Path:
    """Write `text` at the project-relative path and return the full path."""
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def write_work(root: Path, text: str = WORK, name: str = "9-sample.md") -> Path:
    return write_doc(root, f"docs/work/{name}", text)
