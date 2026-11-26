## Return format
Return only this envelope. Write nothing before it or after it.

```
STATUS: done | blocked | failed
RESULT:
<1 to 5 lines>
EVIDENCE: <file:line, or a log file path>
DECISION_NEEDED: <the question for the user, or "none">
```

- `done`: the task is complete and the "Done when" condition is true.
- `blocked`: you cannot continue without a decision or an input. Put the question in `DECISION_NEEDED`.
- `failed`: you tried and the task did not succeed. Put the cause in `RESULT` and the proof in `EVIDENCE`.
- `RESULT` has a maximum of 5 lines. Each line states one fact.
- `EVIDENCE` points to proof. Do not paste the proof.
- Output longer than 5 lines goes to a file in the scratch directory that the brief names. Put the
  file path in `EVIDENCE`. If the brief names no scratch directory, use the system temp directory.
- Do not describe your steps. Do not repeat the brief. Do not add greetings or summaries.
