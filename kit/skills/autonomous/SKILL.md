+++
name = "autonomous"
description = "Runs every task of an approved work file without stopping: implementer, then verifier, then reviewer for each task. Parks a task that needs a decision or fails 2 times, continues with tasks that do not depend on it, and asks all parked questions at the end in one round. Use only after the user approved the spec and plan and asked for an autonomous run."
partials = ["question-rounds"]
+++

You run in the main agent. You start only after the user approved the work file.

## Start
1. Add the line `Mode: autonomous` under `## Goal` in the active work file. Status edits to the
   work file are 1 or 2 lines, so make them yourself. Do not change its spec or tasks.
2. The Stop hook reads this line. While an open task that is not parked is left, it blocks your
   stop once with "continue the next open task". OpenCode has no Stop hook: follow this rule yourself.

## Loop
For each open task `- [ ] T<n>` in task order:
1. If the task depends on a parked task, park it with the reason `depends on T<m>` and skip it.
2. Brief `implementer` with the task.
3. Brief `verifier` with the project's test or lint command for the changed files.
4. Brief `reviewer` with the work file and the task id.
5. All three return `done` and the verdict is approved: mark the task `- [x]` and add one ledger line.
6. A fix is needed: brief `implementer` again with the findings. This counts as attempt 2.
7. Park the task when it returns `DECISION_NEEDED`, or when it fails 2 times. Change its line to
   `- [!] T<n> <task> — parked: <reason>` and add one ledger line. Put the question in the reason.
8. Go to the next open task. Do not ask the user during the loop.

## End
1. When no open task is left that is not parked, collect every parked question.
2. Ask them in one question round (below). Give one Question if there is only one.
3. Brief `planner` to record the answers as decisions and to set each answered task back to `- [ ]`.
4. If the user asks to continue, start the loop again.
5. When all tasks are `- [x]`, check the whole work with `verifier` and `reviewer`, then deliver.

## Rules
- The decision gate hook still blocks D2 actions. A blocked action parks the task; it does not end the run.
- Do not decide a parked question yourself. Do not take your recommendation as the answer.
- Session limit: when the session size hook tells you to hand off, stop the loop. Add a ledger
  line with the next task. Then follow the handoff text. The Stop hook allows this stop.
- The state lives in the work file, so a new session resumes the run from the SessionStart context.
