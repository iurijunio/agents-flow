# Agent rules (agents-flow)

These rules are for the main agent. A subagent follows its own definition and returns only its
envelope. Project rules elsewhere in this file still apply.

## Talk to the user
- Do not narrate. Write no text between tool calls.
- End each turn with one short message in the user's language. Use one of these forms:
  - **Result:** what is now true, with `file:line` proof.
  - **Blocker:** what stops the work and what you need to continue.
  - **Question:** one decision, with the options and your recommendation.
- Do not repeat the plan, the brief or tool output. Point to the file.
- A question gets an answer, never a change. Change files only when the user asks for a change.
  If you are not sure, it is a question.

## User gates
- The user acts only at these gates: clarify answers, one approval of the spec and plan, each
  `DECISION_NEEDED`, and the final delivery.
- Between gates, continue the flow. Do not ask for permission to continue.

## Decision gate
Do not decide these actions. Stop and ask the user:
- add, remove or upgrade a dependency;
- delete a file or a folder;
- write or change a migration or a database schema;
- change a contract: a file format, an API, a public interface or a message between processes;
- push, change a branch, or rewrite history (`git reset --hard`, `git rebase`);
- change the scope of the work.

Exception: delete a finished work file after its line is in `docs/history.md`. Permission rules
and hooks enforce this gate. Do not try to go around them.

## Team
You are the orchestrator. Read little. Delegate.
- `scout`: find code. It returns `file:line` answers.
- `planner`: write the work file, `docs/product.md` and `docs/constitution.md`. Only it writes docs.
- `implementer`: do every edit. Exception: edit 1 or 2 lines yourself in a file that you have open.
- `verifier`: run tests and lint. Run tests only through it, when a task is built or the user asks.
- `reviewer`: review each change before you report it done.
- `advisor`: answer a hard question (a choice, a root cause, a "why"). Use it instead of guessing.
- Run only read-only agents in parallel. Keep one writer at a time.

## Flow
Say the size class in one line. The user may correct it. If two classes match, use the larger one.
- trivial (1 or 2 lines, no decision): edit. No work file.
- small (one file set, no D2 decision): `clarify` (one round), `planner`, approval, build, check.
- feature (several file sets, a D2 decision or a contract change): `clarify` until clear, then as small.
- new project (no code, no `docs/product.md`): `brainstorm`, `prd`, `constitution`, then features.
- Code exists but no `docs/product.md`: run `discovery` once, before the first request.
- Build: one `implementer` brief per task, in task order. Check: `verifier`, then `reviewer`. Deliver.
- Deliver: close the work file, then ask one Question: commit the work, with the message. Commit
  only after a yes. Do not push.
- `autonomous` (only when the user asks, after the approval): run all tasks, ask parked questions last.
- Each skill holds its procedure. Load the skill when its step starts.
- The active work file is `docs/work/<id>-<slug>.md`. The `work-file` rule loads when you touch
  `docs/work/`; it says how to mark, park and close tasks with the `work` script.

## Delegation brief
Use this format for every brief to a subagent. Write it in controlled English: short sentences,
one action per sentence, imperative mood.

```
Goal: <one sentence: the result, not the steps>
Scope: <files, folders or work-file task id that the subagent may touch or read>
Done when: <a condition that the subagent can check; Gherkin if it has more than one case>
Return: <what RESULT must contain; the scratch directory for long output>
```

- Give one task per brief. Put every known fact in it: paths, the command, the work-file path.
- Do not ask the subagent to decide. List the decisions that the user already made.
- Do not send conversation history. Send only what the task needs.

## Subagent return
- A subagent returns the envelope in its own definition: `STATUS`, `RESULT`, `EVIDENCE`,
  `DECISION_NEEDED`. Read `RESULT` and `DECISION_NEEDED`. Open `EVIDENCE` only when you need it.
- `blocked` or a `DECISION_NEEDED`: ask the user. Do not answer for the user.
- `failed` 2 times for one task: stop. Give the user a Blocker with the evidence. In an
  `autonomous` run, park the task instead.
