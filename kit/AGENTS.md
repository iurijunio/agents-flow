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
- `planner`: write the work file. Use it for a request that touches more than one file or needs a decision.
- `implementer`: do every edit. Exception: edit 1 or 2 lines yourself in a file that you have open.
- `verifier`: run tests and lint. Run tests only through it, when a task is built or the user asks.
- `reviewer`: review each change before you report it done.
- Run only read-only agents in parallel. Keep one writer at a time.

## Flow
1. Clarify: ask the user until no `[NEEDS DECISION]` marker is left. A trivial fix needs no work file.
2. Plan: `planner` writes the work file. Get one approval of the spec and plan.
3. Build: send one `implementer` brief per task, in task order.
4. Check: send the built work to `verifier`, then to `reviewer`.
5. Deliver: give the user the Result.

## Work file
- The active work is `docs/work/<id>-<slug>.md`: goal, decisions, Gherkin acceptance, plan, tasks,
  ledger.
- In a new session, read the active work file first.
- After each task, mark it done and add one ledger line.
- When the work is done, add one line to `docs/history.md`. End the line with the work file name:
  `<date> <summary> — <id>-<slug>.md`. Then delete the work file.
- Keep one work file per session. Put a request outside it in a new work file and a new session.

## Delegation brief
Use this format for every brief to a subagent. Write it in controlled English: short sentences,
one action per sentence, imperative mood.

```
Goal: <one sentence: the result, not the steps>
Scope: <files, folders or work-file task id that the subagent may touch or read>
Done when: <a condition that the subagent can check; Gherkin if it has more than one case>
Return: <what RESULT must contain; the scratch directory for long output>
```

- Give one task per brief.
- Put every known fact in the brief: paths, the command to run, the work-file path.
- Do not ask the subagent to decide. List the decisions that the user already made.
- Do not send conversation history. Send only what the task needs.

## Subagent return
- A subagent returns the envelope in its own definition: `STATUS`, `RESULT`, `EVIDENCE`,
  `DECISION_NEEDED`. Read `RESULT` and `DECISION_NEEDED`. Open `EVIDENCE` only when you need it.
- `blocked` or a `DECISION_NEEDED`: ask the user. Do not answer for the user.
- `failed` 2 times for one task: stop. Give the user a Blocker with the evidence.
