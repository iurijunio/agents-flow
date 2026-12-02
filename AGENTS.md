# AGENTS.md — agents-flow (meta repository)

This file guides agents that **develop this repository**. The file installed into other projects is
`kit/AGENTS.md`. `CLAUDE.md` in each place is only a pointer to its `AGENTS.md`. Never duplicate
content between them.

## Purpose
agents-flow is an installable agent engineering kit. A script copies it into a target software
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

## Where things live
- `docs/design.md`: approved design (decisions D1–D6, agent team, communication contract, neutral
  definition format, layout, roadmap, sources). Read it before you change `kit/` or `agents_flow/`.
- `docs/work/<id>-<slug>.md`: the active stage, in the D3 format. Read it first in a new session.
  Only active work lives here.
- `docs/history.md`: one line per finished stage. A finished work file is deleted after its line
  is added.

## Commands
Run from the repo root. Dev tools live in `.venv` (git-ignored).
- Set up: `python -m venv .venv`, then `.venv/Scripts/python -m pip install pytest==8.4.2 ruff==0.14.0`
  (use `.venv/bin/` on macOS/Linux; versions must match `pyproject.toml`).
- Tests: `.venv/Scripts/python -m pytest -q`. One test: `... -m pytest tests/render/test_codex.py::<name>`.
- Lint and format: `.venv/Scripts/ruff check .` and `.venv/Scripts/ruff format --check .`.
- Quality gate scan: `python -m agents_flow.hooks.quality.cli scan <files>`.
- Render the kit: `python scripts/render.py --kit kit --target <dir> [--tools claude,codex,opencode]`.
  Render only into a scratch folder; generated files never go into this repo.
- Dev install (agents, permission rules, hook configs, vendored hooks) into a scratch folder:
  `python scripts/render.py --kit kit --target <dir> --dev-install [--python <cmd>]`.
- Installer: `python scripts/agents_flow.py install|update|uninstall|status --target <dir>`
  (`--dry-run`, `--yes`, `--force`, `--tools`). Run it only on a scratch folder or a copy of a
  project, never on this repo.

## Code map
- `kit/`: content copied into target projects; see Layout in `docs/design.md`. No logic.
- `agents_flow/definitions/`: split frontmatter, validate the contract, load a definition with
  its partials.
- `agents_flow/render/`: one module per tool, plus `serialize.py` (YAML/TOML escaping) and
  `targets.py` (registry of renderers; each renderer owns its output folder).
- `agents_flow/install/`: `writer.py` writes only inside the target; `dev_install.py`, `vendor.py`
  (hook code copy), `tool_config/` (per-tool permission and hook config), `templates/` (OpenCode shim),
  `manifest.py` (manifest and machine file), `merge/` (merges into user files), `plan/` (plan,
  diff, conflicts, apply order), `commands/` (install, update, uninstall, status; all screen
  text in `commands/texts.py`); `scripts/agents_flow.py` only calls `commands/cli.py`.
- `agents_flow/hooks/quality/`: quality gate engine (`rules/` one module per rule, legacy
  compare, report); `install/pre_commit.py`: the git pre-commit hook; rule ids in
  `formats/quality_rules.py`.
- `agents_flow/permissions/rules.py`: reads `kit/permissions/rules.toml`.
- `agents_flow/cli.py`: argument parsing; `scripts/render.py` only calls it.
- `tests/` mirrors `agents_flow/`. `tests/fixtures/kit/` holds fake agents; tests never read `kit/`.

## Rules for work in this repository
- Plan first. Create no file or folder until the user approves the plan for that stage.
- Ask the user before any decision listed in D2 (`docs/design.md`), even in this repo.
- Code standard: `~/.claude/standards/code-standards.md` is the only source. Read it; do not copy
  its limits here.
- Run tests only when a stage is built, never mid-stage.
- Split large work into separate sessions, one writer per file set.
- Base every rule on a current source (Anthropic, OpenAI, Google docs or peer-reviewed papers).
  Add the source to `docs/design.md`, not to the kit text.
- Keep this file short. Design goes to `docs/design.md`; stage state goes to `docs/work/`.
