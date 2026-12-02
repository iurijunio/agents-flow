+++
name = "prd"
description = "Creates or updates docs/product.md, the one-page product document with problem, users, goals, non-goals, constraints and a feature backlog F1..Fn. Use after brainstorm in a new project, after discovery, or when a feature is added, started or finished."
partials = ["question-rounds"]
scripts = ["product"]
status = "python {skill_dir}/scripts/product.py features"
+++

You run in the main agent. `planner` writes `docs/product.md`. You brief it and get the user's approval.

## Product document format
```
# <product name>
## Problem
<1 to 3 sentences>
## Users
- <user group>: <need>
## Goals
- <goal that a person can check>
## Non-goals
- <what the product does not do>
## Constraints
- <stack, platform, law, budget, deadline>
## Features
- F1 <feature> — status: todo | active | done — work: <work file name, or "none">
```
- Keep the document about one page.
- Each feature gives one result that a person can see or use: a screen, a command, an API call.
  Name it by that result, not by a layer ("UI components", "data model", "setup").
- Each feature fits one work file of at most 8 tasks and one session. A big product is many
  features. Put the feature that gives the first runnable result first.
- Keep each feature name under 160 characters. `product.py check` reports a longer one.
- Status `active` has the name of its work file in `docs/work/`. Status `done` has the work file
  name from its `docs/history.md` line.

## Procedure
1. Collect the input: the approved brainstorm list, the discovery map, or the change that the
   user asked for.
2. If a section has no input, ask the missing points in question rounds (below).
3. Brief `planner` to write or update `docs/product.md` in the format above. Give it every answer.
4. Read the planner envelope. Ask the user each `DECISION_NEEDED`.
5. Run `python {skill_dir}/scripts/product.py check`. If it lists faults, brief `planner` to fix them.
6. Give the user one Question: approve `docs/product.md`.
7. To start a feature: run the `clarify` skill first if the feature is not clear. Brief `planner`
   to write its work file. Then run `python {skill_dir}/scripts/product.py set F<n> active --work <work file name>`.
8. When a work file is finished and its line is in `docs/history.md`, run
   `python {skill_dir}/scripts/product.py set F<n> done --work <work file name>`.

## Rules
- A feature is one session. A request outside the active feature goes to a new feature line and a
  new session.
- Do not put a plan, tasks or code into `docs/product.md`. They go into the work file.
- A change to a goal, a non-goal or a constraint is a scope change. Ask the user.
