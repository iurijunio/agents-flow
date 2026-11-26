# Stage 2 — hooks, installer, kit AGENTS.md

## Goal
Enforce the kit rules with hooks instead of prompts, install the kit into a target project, and
ship `kit/AGENTS.md` (the file target projects read).

## Decisions
- Orchestrator: the main agent. No orchestrator subagent.
- Main agent tier: `default`. `strong` only for `planner` and `reviewer`.
- Installer offers to set the main agent model in each tool config (Claude Code `settings.json`,
  Codex `config.toml`, OpenCode `opencode.json`). It asks before it writes, because it changes the
  target project config.
- Autonomy: the main agent chains the flow without asking between steps. The user acts only at
  gates: clarify answers, one approval of spec and plan, any `DECISION_NEEDED`, final delivery.
  The ledger in the work file lets the flow resume after compaction or a new session.
- Session size: a hook measures the conversation size. Over the limit, it blocks and requires a
  handoff: the agent updates the work file ledger and tells the user to open a new session.
- No `worker` agent. The main agent does 1–2 line edits on files it already has open; all other
  edits go to `implementer`.
- Session size limit: 250K tokens, or the model context window if smaller.
- Per-project config: optional `.agents-flow/config.toml` in the target project. Tables
  `[tiers.claude]`, `[tiers.codex]`, `[tiers.opencode]` map `fast|default|strong` to a model id
  (OpenCode accepts `provider/model#variant`). It also holds the session size limit. Missing file
  or key means the default mapping. The installer creates it only after the user accepts; the
  renderer reads it. Format lives in one module (dataclass + read/write + format version).
- `.gitattributes` fixes line endings to LF, so copied kit files do not show false diffs.

## Known gaps this stage closes
- `planner` (`edit`) and `reviewer` (`shell`) are limited only by their prompts until the hooks ship.
- `kit/partials/delegation-brief.md` has no consumer yet; `kit/AGENTS.md` will include it.

## Open questions
None.

## Spec
[NEEDS DECISION: Gherkin acceptance scenarios for each hook and the installer, after the open
questions are answered.]

## Plan
To be written after the spec.

## Tasks
To be planned after the open questions are answered.

## Ledger
- 2026-11-25: design reorganized into `docs/design.md`; stage 2 opened. Sources for rules are now
  kept in `docs/design.md` (one place) instead of commits or work files.
