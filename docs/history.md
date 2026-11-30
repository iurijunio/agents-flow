# History

One line per finished stage: date, stage, result, then the commit or the work file name.

- 2026-11-25 — Stage 1: five neutral subagents in `kit/` and a renderer for Claude Code, Codex and OpenCode (74 tests) — e222ee0
- 2026-11-26 — Stage 2: hook runtime and hooks for Claude Code, Codex and OpenCode, `kit/AGENTS.md`, neutral permission rules, dev install; hooks verified in all 3 real tools (492 tests) — stage-2-hooks-installer.md
- 2026-11-26 — Stage 3: six workflow skills (brainstorm, discovery, clarify, prd, constitution, autonomous) rendered for Claude Code, Codex and OpenCode; phase hint, autonomous Stop check and work file check hooks; dev install writes AGENTS.md; verified in all 3 real tools (585 tests) — stage-3-workflow-skills.md
- 2026-11-27 — Stage 4: skill scripts (work, product, repo_map, constitution) with rendered launchers, path-scoped rules (native in Claude, hook in Codex and OpenCode), rules.toml format 2 (secrets, safe commands, sandbox); verified in all 3 real tools (864 tests) — stage-4-harness.md
- 2026-11-27 — Stage 5 — hardening before the installer: shell writes gated, .agents-flow/runtime/ layout, formats/ package, one source for doc paths and test pattern, shell file reads unfiltered; verified in all 3 real tools (982 tests) — stage-5-hardening.md
- 2026-11-30 — Stage 6 — full installer: `scripts/agents_flow.py` install, update, uninstall, status with plan and diff, manifest ownership, merges into AGENTS.md, CLAUDE.md, .gitignore and tool configs, found command and model offers, rules.toml format 3 with `[permissions]`; verified on a real project copy in all 3 real tools (1263 tests) — stage-6-installer.md
- 2026-11-30 — Stage 7 — quality gate in the kit: stack-aware rules (Python AST rules, file cap for other languages), `[quality]` config, baseline commit with the no-worse rule for legacy code, edit, turn-end, subagent, `scan` and pre-commit entries, installer pre-commit offer, `no-verify` ask rule; global gate skips kit projects; verified on a real project copy with legacy code in all 3 real tools (1443 tests) — stage-7-quality-gate.md
