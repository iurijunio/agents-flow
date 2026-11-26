# agents-flow design

Approved design of the kit. Change a section only after the user approves the change.

## Decisions
- **D1 — Single source, generated copies.** Agent definitions live once in `kit/agents/*.md` in
  the neutral format below. A Python script (standard library only) renders them into each tool's
  native files. Generated files carry a "generated, do not edit" header. Skills follow the Agent
  Skills standard (`SKILL.md`).
- **D2 — Decision gate.** Agents never decide: new dependency, file or folder deletion, migration,
  contract change, push, scope change. They return `DECISION_NEEDED`. A `PreToolUse` hook blocks
  those commands. Sole exception: deleting a finished work file after its line is in
  `docs/history.md` (D3).
- **D3 — One work file per active task.** `docs/work/<id>-<slug>.md` holds goal, decisions,
  spec with Gherkin acceptance, plan, tasks and progress ledger. When done, it becomes one line in
  `docs/history.md` and the file is deleted. No per-feature spec folders.
- **D4 — Reviewer replaces the global `architecture-reviewer`.** The kit `reviewer` takes over its
  rules (responsibility, folders by subject, layers, coupling, contracts, migrations, swallowed
  errors, duplication, pinned dependencies, English, clean root) plus spec compliance and junk
  detection. When the kit reviewer ships, ask the user to update the global `~/.claude/CLAUDE.md`
  rule that requires the old agent. Port `~/.claude/hooks/quality_gate.py` into the kit where it
  fits (rules must become stack-aware).
- **D5 — RTK is optional.** Use it to filter command output when installed. Its hook on native
  Windows PowerShell is undocumented, so the kit must not depend on it.

## Agent team
The main agent is the orchestrator. It talks to the user, runs interactive skills (clarify,
brainstorm), briefs subagents, reads their envelopes and stops at user gates. It reads little:
heavy search goes to `scout`, logs stay with `verifier`.

| Agent | Role | Tier | Access |
|---|---|---|---|
| `scout` | Find code, answer one question, return `file:line` only | fast | read-only |
| `planner` | Turn a request into a work file; list decisions for the user | strong | edit (prompt limits it to `docs/work/`) |
| `implementer` | Execute one task brief; never spawn agents or decide outside the brief | default | edit |
| `verifier` | Run tests/lint only when work is built or the user asks; filtered output; stop after 2 failures with evidence | fast | shell |
| `reviewer` | Spec compliance, code quality, dead code, junk files; never writes | strong | shell (needs `git diff` and the quality check) |

Design basis: multi-agent runs cost about 15x chat tokens and lose on sequential work. Keep the
team small, run only read-only agents in parallel, keep one writer at a time.

## Communication contract
The contract is a format checked by hooks, not a request to "be concise". `kit/AGENTS.md` will
carry it into target projects.
- **Agent to agent:** controlled English based on ASD-STE100. Short sentences, one action per
  sentence, imperative mood, fixed vocabulary. Acceptance criteria use Gherkin.
- **Subagent return envelope:** `STATUS: done|blocked|failed`, `RESULT:` (5 lines or fewer),
  `EVIDENCE:` (`file:line` or a log path), `DECISION_NEEDED:` (or `none`). A `SubagentStop` hook
  rejects a return outside the envelope or over the size cap. Source: `kit/partials/return-contract.md`.
- **Main agent to user:** the same envelope in the user's language (Result / Blocker / Question).
  No progress narration between tool calls. A `Stop` hook rejects narration patterns.

## Neutral definition format (contract between `kit/` and `agents_flow/`)
- One file per agent: `kit/agents/<name>.md`. TOML frontmatter between `+++` lines, then the
  Markdown body (the agent's system prompt). Parsed with `tomllib`.
- Frontmatter keys, all required:
  - `name`: `[a-z0-9-]`, 1–64 chars, equal to the file stem.
  - `description`: 1–1024 chars. Says what the agent does and when to delegate to it.
  - `tier`: `fast` | `default` | `strong`.
  - `access`: `read-only` (read and search) | `shell` (read, search, run commands; no edit tools) |
    `edit` (read, search, run commands, edit files).
  - `partials`: list of names. Each name is a file `kit/partials/<name>.md`, appended to the body
    in list order, separated by one blank line.
- Unknown keys are an error.
- Tier mapping (default; a per-project override is planned): Claude Code `fast=haiku`,
  `default=sonnet`, `strong=opus`. Codex and OpenCode inherit the parent model and set reasoning
  effort `fast=low`, `default=medium`, `strong=high`.
- Access mapping:
  - Claude Code `tools`: read-only = `Read, Grep, Glob`; shell adds `Bash, PowerShell`; edit adds
    `Edit, Write` to shell.
  - Codex: read-only sets `features.shell_tool = false`; shell and edit keep defaults (sandbox is
    inherited from the parent; real blocking comes from hooks).
  - OpenCode (current `permissions:` list of `{action, resource, effect}`): read-only denies `edit`
    and `shell`; shell denies `edit`, allows `shell`; edit allows both. Reasoning effort is a model
    suffix (`model#high`), so it is not rendered while the model is inherited.
- Rendered paths inside the target: `.claude/agents/<name>.md`, `.codex/agents/<name>.toml`,
  `.opencode/agents/<name>.md`. Each starts with a "generated by agents-flow, do not edit" comment.

## Layout
- `kit/`: content copied into target projects: `AGENTS.md`, `agents/`, `partials/`, `skills/`.
- `agents_flow/`: Python package. Subpackages: `definitions/`, `render/`, `install/`, `hooks/`
  (hook logic; each tool config calls these modules, so hooks are tested like other code).
- `scripts/`: thin entry points. `tests/`: mirrors `agents_flow/`.
- `docs/`: this file, `work/` (active stages), `history.md`.

Folders are created by the stage that first uses them.

## Roadmap
- Stage 1: done (see `docs/history.md`).
- Stage 2: hooks, installer, `kit/AGENTS.md`. State in `docs/work/stage-2-hooks-installer.md`.
- Stage 3: workflow skills. Decided:
  - Skills: brainstorm, discovery, clarify, PRD, constitution, autonomous run.
  - Target project docs: `docs/product.md` (one PRD per project; it evolves) and
    `docs/constitution.md` (separate; planner and reviewer read it only when needed).
  - Brainstorm writes nothing. Its approved conclusions go into the work file spec.
  - Clarify and brainstorm run in the main agent, because subagents cannot talk to the user.
  - Clarify asks in rounds of up to 5 multiple-choice questions, with one recommended option,
    until no `[NEEDS DECISION]` marker is left.
  - Flow scales with request size: trivial fix (no file), small task (one clarify round, spec and
    tasks), feature (full flow), new project (brainstorm, PRD, constitution, then features).
  - One work file per session. A request outside the active work file becomes a new work file and a
    new session (opened automatically where the tool allows it, else a ready command for the user).

## Sources
- Agent Skills: https://agentskills.io/specification
- AGENTS.md: https://agents.md/
- Claude Code subagents and hooks: https://code.claude.com/docs/en/sub-agents
- Codex agents, skills, hooks: https://learn.chatgpt.com/docs/agent-configuration/subagents
- OpenCode agents, skills, plugins: https://opencode.ai/docs/agents/
- Context engineering: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- Multi-agent cost: https://www.anthropic.com/engineering/multi-agent-research-system
- Agent scaling limits: https://arxiv.org/abs/2512.08296
- Multi-agent failure modes (MAST): https://arxiv.org/abs/2503.13657
- Message pruning (AgentPrune): https://arxiv.org/abs/2410.02506
- Context rot: https://research.trychroma.com/context-rot
- Writing rules: https://github.com/yzhao062/agent-style
- Output filtering: https://github.com/rtk-ai/rtk
- Workflow sources: https://github.com/github/spec-kit, https://github.com/obra/superpowers
