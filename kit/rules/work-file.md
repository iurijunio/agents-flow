+++
name = "work-file"
paths = ["docs/work/**", "docs/history.md"]
+++

# Work file
- The active work is `docs/work/<id>-<slug>.md`: goal, decisions, Gherkin acceptance, tasks,
  ledger. In a new session, read it first, or run `work.py status` to see the mode, the next task
  and the parked tasks without reading the file.
- The `work` script lives in the `autonomous` skill folder: `.claude/skills/autonomous/scripts/work.py`
  (Claude Code) or `.agents/skills/autonomous/scripts/work.py` (other tools). Run it with `python`.
- After each task, make the status edit with the script, not by hand:
  - done: `work.py mark T<n> done --ledger "<one line>"`. It refuses while a file listed in the
    task's `files:` or `tests:` is missing. Build the file or ask `planner` to fix the task; use
    `--missing-ok` only for a task that deletes files;
  - parked: `work.py park T<n> <reason> --ledger "<one line>"` gives `- [!] ... — parked: <reason>`;
  - answered: `work.py unpark T<n>`.
- `work.py check` checks the format. Other changes to the work file go through `planner`.
- When the work is done, run `work.py close --summary "<result>"`. It adds the line to
  `docs/history.md` (it ends with the work file name) and deletes the work file.
- Keep one work file per session. Put a request outside it in a new work file and a new session.
