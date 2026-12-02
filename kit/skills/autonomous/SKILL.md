+++
name = "autonomous"
description = "Runs every task of an approved work file without stopping: implementer, then verifier, then reviewer for each task. Parks a task that needs a decision or fails 2 times, continues with tasks that do not depend on it, and asks all parked questions at the end in one round. Use only after the user approved the spec and plan and asked for an autonomous run."
partials = ["question-rounds"]
scripts = ["work"]
status = "python {skill_dir}/scripts/work.py status"
+++

You run in the main agent. You start only after the user approved the work file.

## Start
1. Add the line `Mode: autonomous` under `## Goal` in the active work file. Make this one edit
   yourself. Do not change its spec or tasks.
2. Make every other status edit with the work script, not by hand:
   `python {skill_dir}/scripts/work.py <command>`. `status` shows the mode, the next task and the
   parked tasks.
3. The Stop hook reads the `Mode: autonomous` line. While an open task that is not parked is left, it blocks your
   stop once with "continue the next open task". OpenCode has no Stop hook: follow this rule yourself.

## Loop
For each open task `- [ ] T<n>` in task order:
1. If the task depends on a parked task, park it with the reason `depends on T<m>` and skip it.
2. Brief `implementer` with the task.
3. Brief `verifier` with the project's test or lint command for the changed files.
4. Brief `reviewer` with the work file and the task id.
5. All three return `done` and the verdict is approved: run
   `python {skill_dir}/scripts/work.py mark T<n> done --ledger "<one line>"`.
6. A fix is needed: brief `implementer` again with the findings. This counts as attempt 2.
7. Park the task when it returns `DECISION_NEEDED`, or when it fails 2 times: run
   `python {skill_dir}/scripts/work.py park T<n> <reason> --ledger "<one line>"`. Put the question in the reason.
8. Go to the next open task. Do not ask the user during the loop.

## End
1. When no open task is left that is not parked, collect every parked question.
2. Ask them in one question round (below). Give one Question if there is only one.
3. Brief `planner` to record the answers as decisions. Then run `python {skill_dir}/scripts/work.py unpark T<n>` for
   each answered task.
4. If the user asks to continue, start the loop again.
5. When all tasks are `- [x]`, check the whole work with `verifier` and `reviewer`, then deliver.
   After the user accepts the delivery, run `python {skill_dir}/scripts/work.py close --summary "<result>"`.
   Then propose the commit (`AGENTS.md`, Flow, Deliver).

## Rules
- The decision gate hook denies D2 actions with "park this task: <decision>". Park the task with
  that decision as the reason; it does not end the run.
- Do not decide a parked question yourself. Do not take your recommendation as the answer.
- Session limit: when the session size hook tells you to hand off, stop the loop. Add a ledger
  line with the next task. Then follow the handoff text. The Stop hook allows this stop.
- The state lives in the work file, so a new session resumes the run from the SessionStart context.
