+++
name = "clarify"
description = "Removes ambiguity from one request before any plan or code: asks the user direct question rounds with one recommended option each, then briefs planner to write the work file. Use for a small or feature request, or when a work file has a [NEEDS DECISION] marker."
partials = ["question-rounds"]
scripts = ["work"]
+++

You run in the main agent, because only the main agent can talk to the user.

## Procedure
1. Say the size class of the request in one line (see "Flow" in `AGENTS.md`). The user may correct it.
2. If a work file is active (the SessionStart hook names it), run `python {skill_dir}/scripts/work.py status`. Read the
   file only for the parts that you need.
3. Send `scout` for each fact about the code that you need. Do not ask the user for a fact that
   the code gives.
4. List the open points: unknown behavior, edge cases, scope limits, D2 decisions, and each
   `[NEEDS DECISION: ...]` marker in the work file.
5. Ask the open points in question rounds (below).
   - Small request: ask one round only. Put a point that is still open into the work file as
     `[NEEDS DECISION: ...]`.
   - Feature request: ask until no point is left.
6. Brief `planner` with the request, the answers and the `file:line` facts. List each answer as a
   decision that the user made.
7. Read the planner envelope. If `DECISION_NEEDED` is not `none`, ask it in a new round and brief
   `planner` again.
8. Run `python {skill_dir}/scripts/work.py check`. If it lists faults, brief `planner` to fix them.
9. Give the user one Question: approve the spec and plan in the work file, with its path.

## Rules
- Do not write the work file yourself. `planner` is the only doc writer.
- Do not start the build before the user approves the work file.
- The decision gate hook blocks D2 actions. Do not try to go around it; ask the user.
- The envelope check rejects a subagent return outside the format. Read only `RESULT` and
  `DECISION_NEEDED`.
