# AGENTS.md — agents-flow (meta repository)

This file guides agents that **develop this repository**. It is not the file installed into
other projects. That file lives at `kit/AGENTS.md` (see "Two AGENTS.md files").

## Purpose
agents-flow is an installable "agent engineering" kit. A script copies it into a target software
project. The kit makes AI coding work cheaper, quieter and safer. It is agnostic of model, agent
tool and stack. Supported tools: Claude Code, OpenAI Codex CLI, OpenCode. Target their latest
documented formats. Do not inspect the versions installed on this machine.

You build for **other projects**, not for this session. Every rule, agent and hook must work after
it is copied into an unknown repository.

## Goals (in priority order)
1. Cut tokens: no narration, filtered command output, capped retries, small subagent returns.
2. Cut useless messages to the user.
3. Code quality: no dead code, no temporary or orphan files and folders.
4. No important decision without user approval.
5. Lean spec flow: best of spec-kit and superpowers, without their document volume.
6. Automate with scripts and hooks instead of model work.
7. All repository text in English. Only the conversation with the user is in Portuguese.

## Two AGENTS.md files
| File | Reader | Content |
|---|---|---|
| `AGENTS.md` (this file) | Agents working on agents-flow | Purpose, design decisions, repo rules |
| `kit/AGENTS.md` | Agents in a target project | Workflow, communication contract, decision gate |

`CLAUDE.md` in each place is a pointer: the standard header plus `@AGENTS.md`. Never duplicate
content between them.

## Approved design decisions
- **D1 — Single source, generated copies.** Agent definitions live once in `kit/agents/*.md` with
  neutral frontmatter (`name`, `description`, `tier: fast|default|strong`, `access:
  read-only|edit|shell`). A Python script (standard library only) renders them into
  `.claude/agents/*.md`, `.codex/agents/*.toml` and `.opencode/agents/*.md`. Generated files carry a
  "generated, do not edit" header. Skills follow the Agent Skills standard (`SKILL.md`).
- **D2 — Decision gate.** Agents never decide: new dependency, file or folder deletion, migration,
  contract change, push, scope change. They return `DECISION_NEEDED`. A `PreToolUse` hook blocks
  those commands. Sole exception: deleting a finished work file after its line is in
  `docs/history.md` (D3).
- **D3 — One work file per active task.** `docs/work/<id>-<slug>.md` holds goal, decisions,
  acceptance (Gherkin), tasks and progress ledger. When done, it becomes one line in
  `docs/history.md` and the file is deleted. No per-feature spec folders.
- **D4 — Reviewer replaces the global `architecture-reviewer`.** The kit `reviewer` takes over its
  rules (responsibility, folders by subject, layers, coupling, contracts, migrations, swallowed
  errors, duplication, pinned dependencies, English, clean root) plus spec compliance and junk
  detection. The global agent is retired when the kit reviewer ships; at that point, ask the user
  to update the global `~/.claude/CLAUDE.md` rule that requires it. Port
  `~/.claude/hooks/quality_gate.py` into the kit where it fits (rules must become stack-aware).
- **D5 — RTK is optional.** Use it to filter command output when installed. Its hook on native
  Windows PowerShell is undocumented, so the kit must not depend on it.

## Subagent team (first stage)
| Agent | Role | Tier | Access |
|---|---|---|---|
| `scout` | Find code, answer one question, return `file:line` only | fast | read-only |
| `planner` | Turn a request into a work file; list decisions for the user | strong | read-only + work file |
| `implementer` | Execute one task brief; never spawn agents or decide outside the brief | default | edit |
| `verifier` | Run tests/lint only when work is built or the user asks; filtered output; stop after 2 failures with evidence | fast | shell |
| `reviewer` | Spec compliance, code quality, dead code, junk files; never writes | strong | shell (needs `git diff` and the quality check) |

Design basis: multi-agent runs cost about 15x chat tokens and lose on sequential work. So keep the
team small, run only read-only agents in parallel, and keep one writer at a time.

## Communication contract (implemented in `kit/AGENTS.md`, enforced by hooks)
The contract is a format checked by hooks, not a request to "be concise".
- **Agent to agent:** controlled English based on ASD-STE100. Short sentences, one action per
  sentence, imperative mood, fixed vocabulary. Acceptance criteria use Gherkin.
- **Subagent return envelope:** `STATUS: done|blocked|failed`, `RESULT:` (5 lines or fewer),
  `EVIDENCE:` (`file:line` or a log path), `DECISION_NEEDED:` (or `none`). A `SubagentStop` hook
  rejects a return outside the envelope or over the size cap.
- **Main agent to user:** the same envelope in the user's language (Result / Blocker / Question).
  No progress narration between tool calls. A `Stop` hook rejects narration patterns.

When `kit/AGENTS.md` exists, replace this section with a pointer to it.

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
- Tier mapping (default; per-project override comes in stage 2): Claude Code `fast=haiku`,
  `default=sonnet`, `strong=opus`. Codex and OpenCode inherit the parent model and set reasoning
  effort `fast=low`, `default=medium`, `strong=high`.
- Access mapping:
  - Claude Code `tools`: read-only = `Read, Grep, Glob`; shell adds `Bash, PowerShell`; edit adds
    `Edit, Write` to shell.
  - Codex: read-only sets `features.shell_tool = false`; shell and edit keep defaults (sandbox is
    inherited from the parent; real blocking comes from stage 2 hooks).
  - OpenCode (current `permissions:` list of `{action, resource, effect}`): read-only denies `edit`
    and `shell`; shell denies `edit`, allows `shell`; edit allows both. Reasoning effort is a model
    suffix (`model#high`), so it is not rendered while the model is inherited.
- Rendered paths inside the target: `.claude/agents/<name>.md`, `.codex/agents/<name>.toml`,
  `.opencode/agents/<name>.md`. Each starts with a "generated by agents-flow, do not edit" comment.

## Planned layout (approved; folders are created by the stage that first uses them)
- `kit/` — content copied into target projects: `AGENTS.md`, `agents/`, `skills/`. No logic.
- `agents_flow/` — Python package, approved subpackages:
  - `definitions/` — parse and validate neutral agent and skill files.
  - `render/` — one module per target tool (Claude Code, Codex, OpenCode).
  - `install/` — copy the rendered kit into a target project.
  - `hooks/` — hook logic (decision gate, envelope check, narration check, quality gate). Each tool
    config calls these modules, so hook logic is tested like any other code.
- `scripts/` — thin entry points only.
- `tests/` — mirrors `agents_flow/` (`tests/<subpackage>/test_<module>.py`).
- `docs/work/`, `docs/history.md` — this repo uses its own D3 flow.

The scope grows beyond agents, renderer and hooks in later stages. Add each stage here when the
user approves it.

## Status
- Stage 1 built: 5 neutral agents in `kit/`, renderer in `agents_flow/`. Stage 2 next: installer,
  hooks, `kit/AGENTS.md`, per-project tier override.
- Known gaps until stage 2 hooks: planner (`edit`) and reviewer (`shell`) are limited only by their
  prompts. `kit/partials/delegation-brief.md` has no consumer yet; `kit/AGENTS.md` will use it.

## Commands
Run from the repo root. Dev tools live in `.venv` (git-ignored).
- Set up: `python -m venv .venv`, then `.venv/Scripts/python -m pip install pytest==8.4.2 ruff==0.14.0`
  (use `.venv/bin/` on macOS/Linux; versions must match `pyproject.toml`).
- Tests: `.venv/Scripts/python -m pytest -q`. One test: `... -m pytest tests/render/test_codex.py::<name>`.
- Lint and format: `.venv/Scripts/ruff check .` and `.venv/Scripts/ruff format --check .`.
- Quality gate scan: `python ~/.claude/hooks/quality_gate.py scan <files>`.
- Render the kit: `python scripts/render.py --kit kit --target <dir> [--tools claude,codex,opencode]`.
  Render only into a scratch folder; generated files never go into this repo.

## Code map
- `agents_flow/definitions/`: split frontmatter, validate the contract, load a definition with
  its partials.
- `agents_flow/render/`: one module per tool, plus `serialize.py` (YAML/TOML escaping) and
  `targets.py` (registry of renderers; each renderer owns its output folder).
- `agents_flow/install/writer.py`: writes rendered files, only inside the target.
- `agents_flow/cli.py`: argument parsing; `scripts/render.py` only calls it.
- `tests/fixtures/kit/`: fake agents for tests; tests never read the real `kit/`.
- First-commit checklist (per the code standard): `.quality-gate` at root, `pyproject.toml` with
  pinned dependencies and the ruff section, package folders with `__init__.py`, mirrored `tests/`.

## Rules for work in this repository
- Plan first. Create no file or folder until the user approves the plan for that stage.
- Ask the user before any D2 decision, even in this repo.
- Code standard: `~/.claude/standards/code-standards.md` is the only source. Read it; do not copy
  its limits here.
- Run tests only when a stage is built, never mid-stage.
- Split large work into separate sessions, one writer per file set.
- Base every rule on a current source (Anthropic, OpenAI, Google docs or peer-reviewed papers).
  Cite the source in the commit or the work file, not in the kit text.

## References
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
- Writing rules: https://github.com/yzhao062/agent-style
- Output filtering: https://github.com/rtk-ai/rtk
- Workflow sources: https://github.com/github/spec-kit, https://github.com/obra/superpowers
