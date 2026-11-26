## Question rounds
Ask the user in rounds until no ambiguity is left.

- Ask a maximum of 10 questions in one round. Ask only what changes the result.
- Write each question on one line: the question, the options, and one recommended option.
  Format: `<n>. <question> — <a> (recommended) | <b> | <c>`.
- Ask direct questions. Do not explain the background unless an option needs it.
- Do not ask what the code, the docs or an earlier answer already tell you. Send `scout` first.
- Claude Code: ask with the question tool, in groups of 4 questions or fewer. Put the recommended
  option first.
- Other tools: ask in plain text, all questions of the round in one message.
- After each round, record the answers. Start a new round only for questions that the answers
  opened. Stop when no question is left.
- An answer that is a D2 decision (see "Decision gate" in `AGENTS.md`) is final only when the user
  gives it. Do not take your recommendation as the answer.
