+++
name = "discovery"
description = "Onboards an existing repository once: a script maps the stack, commands, folders and rules, read-only scouts answer the rest in parallel, the main agent asks the user about the gaps, and planner drafts docs/product.md and docs/constitution.md for approval. Use when the project has code but no docs/product.md."
partials = ["question-rounds"]
scripts = ["repo_map"]
status = "python {skill_dir}/scripts/repo_map.py"
+++

You run in the main agent. The SessionStart hook says "run discovery" when the project has code
and no `docs/product.md`. Run this skill once per repository.

## Procedure
1. Run `python {skill_dir}/scripts/repo_map.py`. It prints the stack and versions, the test, lint and build commands,
   the top folders, the rule files and the migration folders, each with `file:line`, and a
   `.agents-flow/config.toml` proposal for the commands.
2. Send `scout` agents in parallel, one question each, only for what the script cannot know. They
   are read-only, so parallel runs are safe:
   - entry points, and what the product does for its users;
   - the layer of each top folder (domain, edge, UI, data);
   - contracts: file formats, APIs and database schemas.
3. Join the script output and the scout results into one map. Keep the `file:line` references.
4. List the gaps: what the code does not tell you (users, goals, non-goals, rules that are not
   written down). Ask them in question rounds (below).
5. Brief `planner` to draft `docs/product.md` in the format of the `prd` skill. List each feature
   that already works as `done` with work `none`.
6. Brief `planner` to draft `docs/constitution.md` in the format of the `constitution` skill.
   Base each article on code that exists or on a user answer.
7. Give the user one Question: approve both drafts, with their paths, and the
   `.agents-flow/config.toml` proposal.
8. When the user approves the proposal, brief `implementer` to write it to `.agents-flow/config.toml`.

## Rules
- Do not change code. Discovery writes only the two docs, through `planner`, and the approved
  `.agents-flow/config.toml`.
- Do not read files yourself to build the map. Use the script output, then send `scout`.
- An article that the current code breaks is a question for the user, not a rule to add as it is.
- The envelope check rejects a scout return outside the format, so each scout result stays small.
