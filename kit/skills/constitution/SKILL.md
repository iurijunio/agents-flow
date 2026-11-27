+++
name = "constitution"
description = "Creates or updates docs/constitution.md: at most 15 project articles C1..Cn, each one rule with how to check it (stack, layers, limits, non-negotiables). Use after prd in a new project, after discovery, or when the user sets a new project-wide rule."
partials = ["question-rounds"]
scripts = ["constitution"]
status = "python {skill_dir}/scripts/constitution.py check"
+++

You run in the main agent. `planner` writes `docs/constitution.md`. You brief it and get the
user's approval.

## Constitution format
```
# Constitution
- C1 <one rule> — check: <how a person, a test or a command checks it>
- C2 <one rule> — check: <how> — paths: <glob>, <glob>
```
- Write a maximum of 15 articles.
- Each article has one rule and one check. A rule with no check is not an article.
- Cover only what is specific to this project: the stack and its versions, the layers and the
  allowed imports, limits (size, speed, cost), and non-negotiables (security, data, law).
- Do not repeat the code standard or `AGENTS.md`. Point to them.
- Do not renumber articles. A removed article keeps its id with the text `— removed`.
- Add `— paths: <globs>` when an article covers only some files. Globs are relative to the project
  root and use only `**`, `*` and `{a,b}`. The edit hook then shows the article when a matching
  file changes, and `python {skill_dir}/scripts/constitution.py relevant <files>` lists it for those files.
  An article without paths covers every file.

## Procedure
1. Collect the input: `docs/product.md` constraints, the discovery map, or the user's new rule.
2. List the candidate articles. Ask the user about each unclear rule or check in question rounds
   (below).
3. Brief `planner` to write or update `docs/constitution.md` in the format above.
4. Read the planner envelope. Ask the user each `DECISION_NEEDED`.
5. Run `python {skill_dir}/scripts/constitution.py check`. If it lists faults, brief `planner` to fix them.
6. Give the user one Question: approve `docs/constitution.md`.

## How the articles are used
- Before you brief `planner` or `reviewer`, run `python {skill_dir}/scripts/constitution.py relevant <files>` for the
  files of the task. Put its output in the brief. The agents read no other article.
- `planner` records the article ids in the work file decisions. `reviewer` cites them in findings.
- A change that breaks an article is blocking. A change to an article is a scope change. Ask the user.
