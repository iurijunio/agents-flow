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
