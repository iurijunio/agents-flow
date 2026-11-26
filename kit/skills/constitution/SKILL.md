+++
name = "constitution"
description = "Creates or updates docs/constitution.md: at most 15 project articles C1..Cn, each one rule with how to check it (stack, layers, limits, non-negotiables). Use after prd in a new project, after discovery, or when the user sets a new project-wide rule."
partials = ["question-rounds"]
+++

You run in the main agent. `planner` writes `docs/constitution.md`. You brief it and get the
user's approval.

## Constitution format
```
# Constitution
- C1 <one rule> — check: <how a person, a test or a command checks it>
```
- Write a maximum of 15 articles.
- Each article has one rule and one check. A rule with no check is not an article.
- Cover only what is specific to this project: the stack and its versions, the layers and the
  allowed imports, limits (size, speed, cost), and non-negotiables (security, data, law).
- Do not repeat the code standard or `AGENTS.md`. Point to them.
- Do not renumber articles. A removed article keeps its id with the text `— removed`.

## Procedure
1. Collect the input: `docs/product.md` constraints, the discovery map, or the user's new rule.
2. List the candidate articles. Ask the user about each unclear rule or check in question rounds
   (below).
3. Brief `planner` to write or update `docs/constitution.md` in the format above.
4. Read the planner envelope. Ask the user each `DECISION_NEEDED`.
5. Give the user one Question: approve `docs/constitution.md`.

## How the articles are used
- `planner` reads the constitution only when a change touches what an article covers. It records
  the article ids in the work file decisions.
- `reviewer` reads it the same way and cites article ids in its findings.
- A change that breaks an article is blocking. A change to an article is a scope change. Ask the user.
