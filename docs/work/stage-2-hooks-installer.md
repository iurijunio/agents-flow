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
  (OpenCode accepts `provider/model#variant`). It also holds the session size limit, test command
  patterns, format and lint commands, contract paths and the `AGENTS.md` line cap. Missing file or
  key means the default. The installer creates it only after the user accepts; renderer and hooks
  read it. Format lives in one module (dataclass + read/write + format version).
- `.gitattributes` fixes line endings to LF, so copied kit files do not show false diffs.
- Native permission rules first (`ask`/`deny` in each tool config). Hooks cover only what rules
  cannot express.
- No narration hook. The communication contract is enforced by the envelope check and a
  response-size check. Each check rejects once; the second attempt passes, so no loop is possible.
- Hooks need Python 3 with the standard library only. The installer checks for it.
- Own output filter; no RTK (replaces D5).
- One hook entry point per tool calls one runner; per-tool adapters turn each tool payload into
  one neutral event. Hook logic never reads a tool-specific payload.
- Hook state (retry counts, "rejected once" flags) lives in `.agents-flow/state/`, git-ignored.
- Text a hook injects has no date, time or changing number, so prompt caching keeps working.
- Git pre-commit hook: when the project has no lint configured, it warns once, then stays silent.
- Tool gaps (capability table in `docs/design.md`), fallbacks approved 2026-11-26:
  - No `ask` (Codex PreToolUse, OpenCode `execute.before`): block with `DECISION_NEEDED`; native
    permission rules do the asking.
  - Codex does not name the acting agent: record the active subagent in state from subagent
    start/stop; when unclear, the test guard blocks unless `verifier` is the only active subagent.
    OpenCode: the shim fills `agent` from `context` or `permission.evaluate`.
  - Codex `spawn_agent` input is undocumented: read `prompt` or `message`; skip the brief check
    when neither exists.
  - Codex shell result shape is undocumented: retry limit counts repeats of one command whose
    output shows an error.
  - Codex has no read tool: the read guard detects `cat`, `type`, `Get-Content` in shell commands.
  - Codex replaces output only through `decision: block`: accepted for the output filter.
  - Session size on Codex: sum `token_usage` into state (`tokens_used`); `transcript_path` is not
    stable. OpenCode: append the handoff instruction to the prompt.
  - Stop and SubagentStop reject with block only (no injected text).
  - OpenCode has no blocking Stop: on `session.idle` the shim sends the rejection once as a new
    prompt. No SubagentStop: the end of the subagent tool call stands for it and its result is
    replaced. No SessionStart: inject through the `context` hook. Plugins run Python through a TS
    shim (T5).
  - A rewrite returns `allow` in Claude and Codex: rewrite only commands the native rules allow.
- Approved 2026-11-26 after T2–T4:
  - The installer writes `session_token_limit` from the chosen model's context window; hooks do
    not detect the model.
  - Hook caps (envelope, response, filter lines, search lines) move to the config.
  - Delete `kit/partials/delegation-brief.md`; `kit/AGENTS.md` is its only source.
  - One neutral permission source `kit/permissions/rules.toml` (format version); T5 renders it per
    tool. `kit/permissions/` joins the Layout. Keep the force-push `deny`.
  - The decision gate hook covers what native rules miss: Codex `apply_patch` edits and deletes,
    trailing `--force`, `git -C <dir> push`, wrapper runners, delete scripts. Contract change uses
    the config contract paths; scope change stays a text rule.
  - A `docs/history.md` line ends with the work file name, so the gate can allow its deletion.
- Approved 2026-11-26 after the T2/T4 follow-ups: D2 adds branch change and history rewrite
  (`git reset --hard`, `git rebase`; `git merge` stays free; `git checkout -- <file>` asks). The
  decision gate hook reads the vendored `rules.toml` instead of its own command list (T5), so D2
  commands have one source.
- Hook packages export their own `HANDLERS`; only the main session joins them in
  `agents_flow/hooks/registry.py`, so parallel tasks never edit one file.
- Later stage (not stage 2): Claude status line with context % and cost, token usage report.

## Known gaps this stage closes
- `planner` (`edit`) and `reviewer` (`shell`) are limited only by their prompts until the hooks ship.
- Closed: the delegation brief lives only in `kit/AGENTS.md`; the partial is deleted.

## Open questions
None.

## Spec
Hooks (each scenario holds for Claude Code, Codex and OpenCode unless a tool lacks the event; a
missing event is listed in the capability table, task T1):

```gherkin
Feature: Decision gate
  Scenario: Agent runs a D2 command
    Given an agent runs "git push", a package install, a file delete or edits a contract path
    When the hook sees the tool call
    Then the tool asks the user, or the call is blocked with "DECISION_NEEDED"
  Scenario: Finished work file
    Given "docs/history.md" holds the line of a work file
    When an agent deletes that work file
    Then the call passes

Feature: Retry limit
  Scenario: Same command fails again
    Given the same normalized command failed 2 times in this session
    When an agent runs it a third time
    Then the call is blocked and the agent must report "STATUS: failed" with the evidence

Feature: Output filter
  Scenario: Noisy command
    Given a command whose output is over the filter cap
    When it finishes
    Then the agent receives errors, failures, a summary and the full-log path only
  Scenario: Search output
    Given a search returns more lines than the cap
    Then the agent receives the first lines and the total count

Feature: Read guard
  Scenario: Generated or large file
    Given a lockfile, a minified file, a file in "dist/", "build/", "node_modules/" or "coverage/",
      or a file over the size cap
    When an agent reads the whole file
    Then the read is blocked with a hint to search or read a line range

Feature: Tests only through the verifier
  Scenario: Main agent or implementer runs tests
    Given a command matches a test pattern from the config
    When the main agent or "implementer" runs it
    Then the call is blocked with "delegate to verifier"

Feature: Delegation brief
  Scenario: Brief without the required fields
    Given a subagent call whose prompt lacks "Goal", "Scope", "Done when" or "Return"
    Then the call is blocked and the hook lists the missing fields

Feature: Envelope and size checks
  Scenario: Subagent return outside the envelope
    Given a subagent return without "STATUS", "RESULT", "EVIDENCE", "DECISION_NEEDED" or over the cap
    Then the return is rejected once with the missing parts
    And a second return passes and is marked "unchecked" in the hook state
  Scenario: Long final message
    Given a main agent final message over the response cap
    Then it is rejected once

Feature: Session size
  Scenario: Over the limit
    Given the session is over the configured limit
    When the user sends a prompt
    Then the agent must update the work file ledger and give the user a new-session command

Feature: Session continuity
  Scenario: Session start
    Given one active work file
    Then the hook injects its goal, its open tasks and its last ledger entry, with no timestamps
  Scenario: Before compaction
    Then the hook appends to the ledger the changed files and the open tasks, without the model

Feature: Edit checks
  Scenario: File edited
    Given format and lint commands in the config for the file type
    When an agent edits the file
    Then the hook formats and lints only that file and returns only the problems and their count

Feature: Junk files
  Scenario: Turn ends with temporary files
    Given an untracked file matches a temporary pattern (".tmp", "scratch", "debug", "*.bak", "*.orig")
    Then the hook rejects the end of the turn once and lists the files
```

Installer and git hook:

```gherkin
Feature: Install
  Scenario: Dry run
    When the user runs the installer with "--dry-run"
    Then it prints the files it would create or change, and writes nothing
  Scenario: Install
    When the user accepts the plan
    Then it renders the agents, vendors the hooks to ".agents-flow/hooks/", merges hook and
      permission config into each tool config, merges "kit/AGENTS.md" into the target "AGENTS.md"
      between marker lines, writes a hash manifest, and asks before each config, model and git hook
  Scenario: Update
    Given a manifest
    When the user runs the installer again
    Then it replaces only files whose hash matches the manifest, and lists files the user changed
  Scenario: Uninstall
    Then it removes only files in the manifest and the marked block, after the user confirms
  Scenario: No Python
    Given Python 3 is not found
    Then it stops before writing and says what to install

Feature: Pre-commit
  Scenario: Commit with problems
    Given staged files fail lint, the junk check or the quality check, or "AGENTS.md" is over the cap
    Then the commit is blocked with the problems only
  Scenario: No lint configured
    Then the hook warns once and records it in the hook state
```

## Plan
Files (new unless marked):
- `agents_flow/config/`: `model.py` (config dataclass, defaults, format version), `store.py`
  (read/write `.agents-flow/config.toml`).
- `agents_flow/hooks/`: `events.py` (neutral event), `adapters/` (`claude.py`, `codex.py`,
  `opencode.py`), `runner.py` (entry: payload in, decision out), `state.py`, `guards/`
  (`decision_gate.py`, `read_guard.py`, `test_guard.py`, `brief_guard.py`), `checks/`
  (`retry_limit.py`, `envelope.py`, `response_size.py`, `session_size.py`, `junk.py`),
  `output/` (`filter.py`, `rules.py`, `search_cap.py`), `context/` (`session_start.py`,
  `pre_compact.py`), `edits/format_lint.py`.
- `agents_flow/quality/`: port of `quality_gate.py`; Python rules first, other stacks skip.
- `agents_flow/install/`: `writer.py` (changed), `manifest.py`, `plan.py` (dry-run diff),
  `agents_md.py` (marker merge), `tool_config/` (`claude.py`, `codex.py`, `opencode.py`),
  `git_hook.py`, `python_check.py`; OpenCode plugin template (a thin TS shim that calls the runner).
- `agents_flow/cli.py` (changed): `install`, `update`, `uninstall`, `--dry-run`.
- `kit/AGENTS.md` (80 lines or fewer): communication contract, user gates, flow, delegation brief.
- `.gitattributes`. `tests/` mirrors every new folder.

## Tasks
Each session has one writer per file set. T1 runs first; T2–T4 can then run in parallel.
- [x] T1 — Capability check and runtime (session A): table of what each tool supports per event
  (block, ask, rewrite input, replace output, inject context); `config/`, `events.py`,
  `adapters/`, `runner.py`, `state.py`. A scenario a tool cannot support goes to the user as a
  decision before T2.
- [ ] T2 — Guards (session B): `guards/`, `checks/retry_limit.py`, `edits/`.
- [ ] T3 — Checks, filter and context (session C): rest of `checks/`, `output/`, `context/`.
- [ ] T4 — Kit text (session D): `kit/AGENTS.md`, native permission rules per tool.
- [ ] T5 — Minimal dev install (session E, after T1–T4): extend the render CLI to write, into a
  scratch project, the agents, the permission rules rendered from `rules.toml`, each tool's hook
  config, the vendored hooks and the OpenCode TS shim. Approved 2026-11-26: the full installer
  (dry-run diff, manifest, update, uninstall, model offer, `AGENTS.md` marker merge, git hook,
  `quality/` port) moves to a final stage after the workflow skills; its Install and Pre-commit
  scenarios above move with it.
- [ ] T6 — Verify: tests, ruff, quality gate, dev install into a scratch project and one real hook
  run per tool, `reviewer` pass.

## Ledger
- 2026-11-25: design reorganized into `docs/design.md`; stage 2 opened. Sources for rules are now
  kept in `docs/design.md` (one place) instead of commits or work files.
- 2026-11-25: brainstorm closed; decisions, spec and plan recorded. User approved spec and plan; T1 started.
- 2026-11-26: T1 done (166 tests). User approved all 16 tool-gap fallbacks. T2, T3, T4 started.
  Open low items: `config/store.py` imports TOML quoting from `render/serialize.py`; `HookEvent`
  `text` and `detail` mean different things per event.
- 2026-11-26: T2, T3, T4 returned. Main session wired all handler maps in `registry.py`; 366 tests,
  ruff and quality gate clean. Open for T5: `docs/design.md` must list Codex `SubagentStart` and
  `PostModelRequest`; OpenCode shim contract gained `agentMode` and `append_prompt`; a Stop
  rejection on OpenCode still sets its "rejected once" flag. Seven decisions wait for the user.
