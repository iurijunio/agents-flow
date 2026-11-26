+++
name = "discovery"
description = "Onboards an existing repository once: read-only scouts map the code in parallel, the main agent asks the user about the gaps, and planner drafts docs/product.md and docs/constitution.md for approval. Use when the project has code but no docs/product.md."
partials = ["question-rounds"]
+++

You run in the main agent. The SessionStart hook says "run discovery" when the project has code
and no `docs/product.md`. Run this skill once per repository.

## Procedure
1. Send `scout` agents in parallel, one question each. They are read-only, so parallel runs are safe:
   - entry points, and what the product does for its users;
   - stack, languages, frameworks and their declared versions;
   - top folders and the layer of each one (domain, edge, UI, data);
   - test, lint and build commands, and where they are declared;
   - contracts: file formats, APIs, database schemas and migrations;
   - project rules that already exist: `AGENTS.md`, `CLAUDE.md`, linters, CI config.
2. Join the scout results into one map. Keep the `file:line` references.
3. List the gaps: what the code does not tell you (users, goals, non-goals, rules that are not
   written down). Ask them in question rounds (below).
4. Brief `planner` to draft `docs/product.md` in the format of the `prd` skill. List each feature
   that already works as `done` with work `none`.
5. Brief `planner` to draft `docs/constitution.md` in the format of the `constitution` skill.
   Base each article on code that exists or on a user answer.
6. Give the user one Question: approve both drafts, with their paths.

## Rules
- Do not change code. Discovery writes only the two docs, through `planner`.
- Do not read files yourself to build the map. Send `scout`.
- An article that the current code breaks is a question for the user, not a rule to add as it is.
- The envelope check rejects a scout return outside the format, so each scout result stays small.
