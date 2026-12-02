# agents-flow design

Approved design of the kit. Change a section only after the user approves the change.

## Decisions
- **D1 — Single source, generated copies.** Agent definitions live once in `kit/agents/*.md` in
  the neutral format below. A Python script (standard library only) renders them into each tool's
  native files. Generated files carry a "generated, do not edit" header. Skills follow the Agent
  Skills standard (`SKILL.md`).
- **D2 — Decision gate.** Agents never decide: new dependency, file or folder deletion, migration,
  contract change, push, branch change or history rewrite (`git reset --hard`, `git rebase`;
  `git merge` stays free), scope change. They return `DECISION_NEEDED`. A `PreToolUse` hook blocks
  those commands, and edits or shell writes (redirection, `Set-Content`, `Out-File`, `New-Item`,
  `tee`, the target of `cp`/`mv`/`Copy-Item`/`Move-Item`, `sed -i`) to migration and contract
  paths; code run through `python -c` and similar is out of the hook's reach. Sole exception: deleting a finished work file after its line is in
  `docs/history.md` (D3).
- **D3 — One work file per active task.** `docs/work/<id>-<slug>.md` holds goal, decisions,
  spec with Gherkin acceptance, plan, tasks and progress ledger. When done, it becomes one line in
  `docs/history.md` and the file is deleted. No per-feature spec folders. Two markers: a
  `Mode: autonomous` line under `## Goal` (the autonomous skill sets it), and a parked task
  `- [!] T<n> … — parked: <reason>` (a task with `DECISION_NEEDED` or 2 failures). Hooks read
  both, so the state survives a new session. Skill scripts make the mechanical edits (task marks,
  ledger lines, the history line and the delete on close); the planner writes the content.
- **D4 — Reviewer replaces the global `architecture-reviewer`.** The kit `reviewer` takes over its
  rules (responsibility, folders by subject, layers, coupling, contracts, migrations, swallowed
  errors, duplication, pinned dependencies, English, clean root) plus spec compliance and junk
  detection. When the kit reviewer ships, ask the user to update the global `~/.claude/CLAUDE.md`
  rule that requires the old agent. Port `~/.claude/hooks/quality_gate.py` into the kit where it
  fits (rules must become stack-aware). Stage 7 ports it (see "Quality gate"). After its real
  runs, the global gate skips projects with `.agents-flow/manifest.json`, and `~/.claude/CLAUDE.md`
  says: kit projects use the kit gate and the kit `reviewer`; other projects keep `.quality-gate`
  and `architecture-reviewer`.
- **D5 — Own output filter, no RTK.** The kit filters command and search output with its own hook
  (errors, failures, summary, full-log path). RTK has no documented hook on native Windows
  PowerShell, and a foreign binary is a dependency the user must approve. A shell file read
  (`cat`, `Get-Content`, `head`, `sed -n`, optionally piped into a slicer such as `Select-Object`)
  is not command output: it passes up to 500 lines, because Codex reads files only through the shell.
- **D6 — Native rules first, Python hooks second.** Use each tool's `ask`/`deny` permission rules
  where they can express the rule. Hooks cover the rest. Hooks need Python 3 with the standard
  library only. Injected text has no date, time or changing number (prompt caching).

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
| `advisor` | Answer one hard question (a choice, a root cause, a "why") with evidence, options and a recommendation; the main agent asks it instead of guessing | strong | read-only |

In Claude Code and Codex the session is the main agent, guided by `kit/AGENTS.md`. OpenCode needs a
primary agent, so the kit ships `orchestrator` (`role = "main"`): the project's default agent, the
built-in `build`, `plan`, `general` and `explore` off, edits denied (every edit goes to
`implementer`), and an approval box on each `implementer` call.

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
  No progress narration between tool calls. A `Stop` hook rejects a final message over the size
  cap. Each check rejects once; the second attempt passes, so no loop is possible.

## Neutral definition format (contract between `kit/` and `agents_flow/`)
- One file per agent: `kit/agents/<name>.md`. TOML frontmatter between `+++` lines, then the
  Markdown body (the agent's system prompt). Parsed with `tomllib`.
- Frontmatter keys, required unless marked optional:
  - `name`: `[a-z0-9-]`, 1–64 chars, equal to the file stem.
  - `description`: 1–1024 chars. Says what the agent does and when to delegate to it.
  - `tier`: `fast` | `default` | `strong`.
  - `access`: `read-only` (read and search) | `shell` (read, search, run commands; no edit tools) |
    `edit` (read, search, run commands, edit files).
  - `partials`: list of names. Each name is a file `kit/partials/<name>.md`, appended to the body
    in list order, separated by one blank line.
  - `role` (optional): `subagent` (default) | `main`. A main agent must be named `orchestrator`
    (so a kit has at most one) and is rendered only for OpenCode, as `mode: "primary"` with no
    model (it uses the session model).
  - `ask_before` (optional, main agent only): agent names; OpenCode gets a `subagent` `ask` rule
    for each, so the user approves every call.
- Unknown keys are an error.
- Tier mapping (default; `[tiers.<tool>]` in the project config overrides it, see "Project
  config"): Claude Code `fast=haiku`, `default=sonnet`, `strong=opus`. Codex and OpenCode inherit
  the parent model and set reasoning effort `fast=low`, `default=medium`, `strong=high`. The
  renderer reads the tiers from the project config of the target.
- Access mapping:
  - Claude Code `tools`: read-only = `Read, Grep, Glob`; shell adds `Bash, PowerShell`; edit adds
    `Edit, Write` to shell.
  - Codex: read-only sets `features.shell_tool = false`; shell and edit keep defaults (sandbox is
    inherited from the parent; real blocking comes from hooks).
  - OpenCode (current `permissions:` list of `{action, resource, effect}`): read-only denies `edit`
    and `shell`; shell denies `edit`; edit writes no rule. Agent rules never `allow`: OpenCode adds
    them after the project rules and applies the last match, so an `allow` on `*` would undo the
    project's `ask` and `deny` rules. Reasoning effort is a model suffix (`model#high`), so it is
    not rendered while the model is inherited.
- Rendered paths inside the target: `.claude/agents/<name>.md`, `.codex/agents/<name>.toml`,
  `.opencode/agents/<name>.md`. Each starts with a "generated by agents-flow, do not edit" comment.

## Skill definition format (contract between `kit/` and `agents_flow/`)
- One folder per skill: `kit/skills/<name>/SKILL.md`. TOML frontmatter between `+++` lines, then
  the Markdown body. Parsed with the agent frontmatter parser.
- Frontmatter keys, all required: `name` (Agent Skills name rules: `[a-z0-9-]`, 1–64 chars, no
  leading, trailing or double `-`; equal to the folder name), `description` (1–1024 chars; says
  what the skill does and when to use it), `partials` (as for agents). Unknown keys are an error.
- Other files in the skill folder (for example `references/`) are copied unchanged.
- Rendered paths inside the target: `.claude/skills/<name>/SKILL.md` (Claude Code) and
  `.agents/skills/<name>/SKILL.md` (Codex reads only this folder; OpenCode also reads it, so it is
  written once when either tool is selected).
- Rendered file: YAML frontmatter with `name` and `description` only, then a "generated by
  agents-flow, do not edit" comment, then the body with its partials.
- Invocation: every skill may be loaded by the model and called by the user (`/name` in Claude,
  `$name` in Codex, `@name` in OpenCode). No `disable-model-invocation`, no `agents/openai.yaml`.
  Skills run in the main agent (no `context: fork`).
- Hooks depend on the skill name `autonomous` (`AUTONOMOUS_SKILL` in
  `agents_flow/formats/work_file.py`). Renaming that skill is a contract change.
- Marker `{skill_dir}` in the body: the folder of the rendered skill. Claude renders
  `${CLAUDE_SKILL_DIR}`; Codex and OpenCode render the project-relative path of the skill
  (`.agents/skills/<name>`).
- Frontmatter key `scripts` (optional, list of script names from `agents_flow/skill_scripts/`):
  each name becomes a launcher `scripts/<name>.py` in the rendered skill. Claude also gets
  `allowed-tools` for those launchers. Optional key `status` (one read-only script command):
  Claude renders it as `!` injection at the top of the body; Codex and OpenCode render a
  "Run first: `<command>`" step.

## Skill scripts (contract between `kit/` and `agents_flow/`)
- Code lives in `agents_flow/skill_scripts/<name>.py`, standard library only, tested like the
  hooks. The launcher in the skill adds the vendored `.agents-flow/runtime/` folder to `sys.path` and
  calls the module's `main`. One source, no copied logic.
- Scripts: `work` (`status`, `mark`, `park`, `unpark`, `check`, `new`, `close`), `product`
  (`features`, `set`, `check`), `repo_map`, `constitution` (`check`, `relevant`).
- Output: `OK` or one fault per line with its fix, at most 60 lines. Exit 0 pass, 1 fault, 2 usage
  error. Every script has `--help`. A repeated run gives the same result and output. Paths in
  output use forward slashes; findings carry `file:line`.
- Scripts write only `docs/work/`, `docs/product.md`, `docs/constitution.md` and
  `docs/history.md`. `work close` adds the history line and deletes the work file (the D2
  exception in D3).
- `work check` and the doc format hook share `agents_flow/formats/work_format.py`; `product
  check` and the same hook share `agents_flow/formats/product_format.py`. The hook
  (`hooks/checks/doc_format_check.py`) checks each edited work file and `docs/product.md`.
- Trusted marks (stage 10): `work mark T<n> done` refuses while a path in the task's `files:` or
  `tests:` field is missing (`--missing-ok` for a task that deletes files). The PreCompact ledger
  line cuts a task title before its first ` — ` field.
- Feature slices (stage 9): a work file has at most 8 tasks (`work_format.TASK_CAP`); `product
  check` reports a feature name over 160 characters as too big for one feature; `work mark T<n>
  done` prints a note (exit 0) when an earlier task is still open. The planner orders tasks so the
  first one gives a runnable result; at delivery the main agent closes the work file and asks
  one Question to commit, never pushes. Source: Anthropic, effective harnesses for long-running
  agents (one end-to-end feature at a time, a commit after each, verify as a user would).
- `repo_map` replaces the four fact scouts of `discovery`: stack and versions from manifests;
  test, lint and build commands (manifests, Makefile, CI files); top folders; rule files;
  migration folders. Found commands become a `.agents-flow/config.toml` proposal for the user.
- Constitution articles take an optional `— paths: <globs>` suffix. `constitution relevant
  <files>` prints only the articles whose globs match, plus articles without paths, for planner
  and reviewer briefs.

## Rule definition format (contract between `kit/` and `agents_flow/`)
- One file per path-scoped rule: `kit/rules/<name>.md`. TOML frontmatter between `+++` lines,
  then the Markdown body (at most 40 lines).
- Frontmatter keys, all required: `name` (`[a-z0-9-]`, equal to the file stem), `paths` (list of
  globs relative to the project root; only `**`, `*` and `{a,b}` are allowed). Unknown keys are an
  error.
- Claude: native `.claude/rules/<name>.md` with YAML `paths` and the body.
- Codex: hook `context/path_rules` on PreToolUse of `apply_patch` (paths from the patch; edits
  only) returns the body as `additionalContext`. OpenCode: the same handler on PostToolUse of
  `read` and `edit` appends the body to the result.
- Each rule is injected once per session. The injected list resets on SessionStart with source
  `compact`. The handler also injects constitution articles whose `paths` match the edited file,
  in all three tools.
- Kit rules: `work-file` (`docs/work/**`; this text leaves `kit/AGENTS.md`), `migrations`,
  `tests`, `dependencies`, `secrets`.

## Permission rules format (contract between `kit/` and `agents_flow/`)
- One file: `kit/permissions/rules.toml`, parsed with `tomllib`. It holds the native `ask`/`deny`
  rules for D2 (D6). The installer renders it into each tool config.
- Top-level keys: `format_version` (integer, now `3`), `rule` (array of tables), and the tables
  `secrets`, `safe_commands`, `sandbox` (described at the end of this section). Unknown keys at
  any level and an unsupported `format_version` are errors. Format 3 adds the rule `id`.
- Each `[[rule]]`:
  - `id`: `[a-z0-9-]`, unique in the file. Required. Kit ids: `push`, `branch`, `dependency`,
    `delete`, `migration` (commands), `schema` (migration and schema paths), `no-verify`,
    `force-push`. The project config turns a rule off by its id; `force-push` cannot be turned off.
  - `category`: `push` | `branch` (also history rewrite) | `dependency` | `delete` | `migration` (includes schema files)
    | `commit` (a commit that skips the git hooks). Required.
  - `effect`: `ask` | `deny`. Required.
  - `reason`: one sentence. Required. Codex renders it as `justification`; Claude and OpenCode
    have no field for it and drop it.
  - At least one pattern key. A tool with no key of its own in a rule skips that rule.
    - `commands`: command prefixes, words split by one space. Rendered per tool: Claude
      `Bash(<c> *)` and `PowerShell(<c> *)`; Codex `prefix_rule(pattern = <words>)`; OpenCode
      `{action = "shell", resource = "<c> *"}`. In Claude and OpenCode a pattern that ends in
      ` *` also matches the bare command (`git push`), so one pattern per prefix is enough.
    - `shell_globs`: whole-command globs (`*` matches any text) for Claude `Bash(...)`,
      `PowerShell(...)` and OpenCode `shell`.
    - `codex_prefixes`: Codex `pattern` lists; an inner list holds alternatives for one word
      (mixed arrays are valid TOML 1.0).
    - `claude_paths`: gitignore-style paths for Claude `Edit(...)`.
    - `opencode_paths`: OpenCode `edit` resource globs.
- Effect mapping: Claude `ask`/`deny` lists; Codex `prompt`/`forbidden`; OpenCode `ask`/`deny`.
- Rendered places: Claude `.claude/settings.json` `permissions`; Codex
  `.codex/rules/agents-flow.rules`; OpenCode `opencode.json` `permissions`. The hooks read a copy
  at `.agents-flow/rules.toml`.
- Order: rules render in file order. Claude (deny > ask > allow) and Codex (most restrictive
  wins) do not depend on order. OpenCode applies the last match, so the installer writes the
  project's rules, then the kit rules, then the project's `deny` rules again; a project `deny`
  never drops to a kit `ask`, and `deny` rules stay last in `rules.toml`.
- Not expressible natively, left to the decision-gate hook: Codex `apply_patch` edits and deletes,
  flags after a Codex prefix, `git -C <dir> push`, wrapper runners, delete scripts.
- `no-verify` (`ask`, category `commit`): `git commit --no-verify` or `-n`, also inside a short
  flag group (`-nm`). Claude and OpenCode use `shell_globs`; Codex has a prefix for the flag right
  after `commit`, and the decision gate catches the flag anywhere else in the command.
- `[secrets]` `paths` (globs) and `except` (globs). Kit list: `.env`, `.env.*`, `**/*.pem`,
  `**/*.key`, `**/id_rsa*`, `secrets/**`; except `.env.example`. Rendered: Claude
  `Read(./<glob>)` deny, then each exception as a later `Read(!/<glob>)` deny; OpenCode `read` deny with the exceptions as later `allow`; Codex has no
  read rule, so `read_guard` blocks shell reads of these paths.
- `[safe_commands]` `commands` (prefixes, as in `[[rule]]`): git read-only only (`git status`,
  `git diff`, `git log`, `git show`). The installer adds, per render: the skill script launchers
  of the installed tools with the install's Python command (`<python> .claude/skills/<skill>/scripts/<script>.py`
  for Claude, `<python> .agents/skills/...` for Codex and OpenCode), and the test and lint
  commands in `.agents-flow/config.toml` that the user approved. Rendered: Claude `allow`; Codex
  `prefix_rule` with `decision = "allow"`; OpenCode `shell` allow.
- Project changes (`[permissions]` in the project config): rules in `off` are not rendered and
  the hooks skip them; `secrets_add` joins `[secrets] paths`, `secrets_except` joins `except`.
- `[sandbox]` `mode = "workspace"`, `network = false`. Rendered: Claude `sandbox.enabled = true`
  with `autoAllowBashIfSandboxed = true` (no effect on native Windows) and
  `permissions.defaultMode = "acceptEdits"`; Codex `sandbox_mode = "workspace-write"`,
  `approval_policy = "on-request"`, `sandbox_workspace_write.network_access = false` (dotted key)
  in a marked block at the top of `.codex/config.toml`; OpenCode `external_directory` ask.
- Not set: `disableBypassPermissionsMode`, network access.
- With `Mode: autonomous` in the work file, `decision_gate` returns deny with
  "park this task: <decision>" instead of the native ask, so the run parks the task and goes on.

## Project config (`.agents-flow/config.toml`)
- Belongs to the user. One read/write module: `agents_flow/config/store.py`. The installer adds
  only the items the user accepted, with a format-keeping TOML edit; it never rewrites the file.
  `uninstall` keeps it. A missing file or key means the default.
- Keys: `format_version`; caps `session_token_limit`, `agents_md_line_cap`, `envelope_char_cap`,
  `response_char_cap`, `filter_line_cap`, `search_line_cap`; `test_patterns` (an approved test
  command is a literal pattern, `config/test_patterns.py`); `contract_paths` (globs the decision
  gate guards; accepted migration folders the kit globs miss go here); `[format]` and `[lint]`
  (extension to a command with `{path}`).
- `[tiers.<tool>]`: `fast`, `default`, `strong` → model id. A table replaces the default table of
  that tool; an empty table means "inherit the parent model". Unknown tool or tier is an error.
- `[permissions]`: `off` (list of rule ids from `rules.toml`; `force-push` or an unknown id is an
  error), `secrets_add`, `secrets_except` (glob lists). The install plan shows the protection the
  user loses.
- `[quality]` (see "Quality gate"): `enabled` (default `true`), `file_lines` (500),
  `function_lines` (40), `test_function_lines` (60), `params` (5), `english` (`false`), `off`
  (list of quality rule ids, default empty). Limits are positive integers; an unknown rule id is
  an error. Defaults live in `config/model.py`.
- A bad key or value is an error that names the key and its line; `status` reports it.

## Quality gate
Blocks code that breaks the size and shape limits, without forcing a rewrite of legacy code.
Port of `~/.claude/hooks/quality_gate.py` (D4).

Rules (ids are the names used in `[quality] off` and in every message):
- Python, parsed with `ast`, one module per rule:
  - `file-lines`: file length over `file_lines`.
  - `function-lines`: function length over `function_lines`, or `test_function_lines` in a test
    file (`tests/` folder or `test_*.py`).
  - `params`: more than `params` parameters, without `self` and `cls`; test files are exempt.
  - `swallowed-except`: bare `except:`, or a handler whose body is only `pass`, `continue`,
    `break`, `return None` or a constant, unless its line has `# swallow: <reason>`.
  - `private-use`: a `_name` imported from another module, or `module._name` on an imported
    module (dunder names are public).
  - `import-alias`: an alias of 3 or fewer characters, except `np`, `pd`, `pl`, `plt`.
  - `english`: non-ASCII text in a name, comment or docstring. Off unless `english = true`.
  - A Python file that does not parse gets `file-lines` and one `syntax` finding; no other rule
    runs. `syntax` cannot be turned off.
- Other languages: `file-lines` only. Code extensions (fixed list): `py`, `js`, `jsx`, `mjs`,
  `cjs`, `ts`, `tsx`, `vue`, `svelte`, `go`, `rs`, `java`, `kt`, `kts`, `scala`, `swift`, `c`,
  `h`, `cc`, `cpp`, `hpp`, `cs`, `rb`, `php`, `dart`, `lua`, `sh`, `ps1`. Function and parameter
  rules come from the project linter when `[lint_stdin]` maps the extension: the command reads the
  file text from stdin and names it with `{path}`; only errors (severity 2) become
  `lint:<rule>` findings. A missing tool, a timeout or output that does not parse gives no
  finding, so a misconfigured linter never blocks an edit. The kit never edits linter config.
- Skipped paths: git-ignored files, any `vendor/`, `node_modules/`, `dist/`, `build/` folder,
  migration paths (the kit migration globs plus `contract_paths`), lockfiles, `.agents-flow/`, and
  files the manifest lists as kit-written.

Legacy code:
- The manifest records `quality_baseline`: the commit `HEAD` pointed to at the first install
  (`update` keeps it). Empty when the repository has no commit; then every file is new.
- A file absent from the baseline tree is new: every rule applies. A file present in it is legacy.
- A legacy file may change but not get worse. The engine checks its `HEAD` version (in every
  entry, pre-commit included) with the same rules and matches
  findings by rule and symbol (qualified function name, imported name; file-level rules match by
  rule). A new finding blocks; a match blocks when its measure (lines, parameters) grows or its
  count for that rule and symbol grows. A legacy file missing from `HEAD` is checked as new.

Engine (`agents_flow/hooks/quality/`):
- `check_files(request) -> QualityResult`. The request holds the project root, the limits (from
  `Config`), the project-relative paths and the content source: `worktree` (files on disk) or
  `staged` (`git show :<path>`). The result holds the findings, each with `path`, `line`, `rule`,
  `measure`, `limit`, `symbol`; it also takes `contract_paths` to skip. The engine reads git for the baseline, the old version and ignore rules; a
  git failure is logged and the file is checked as new.
- Report: at most 20 findings, one `path:line rule (measure > limit) symbol` per line (yes/no
  rules have no measure; file-level rules no symbol), then the total
  when it is larger, then one line: how to turn a rule off (`[quality] off = ["<id>"]` in
  `.agents-flow/config.toml`). Paths use forward slashes.
- `[quality] enabled = false` turns every entry off. The kit gate ignores `.quality-gate`.
- `text_findings(root, config, path, text)` = the built-in rules plus the `[lint_stdin]` linter
  output for that extension. The write entry runs it on the new text and on the old text, so the
  no-worse comparison covers linter findings too.

Entries (one engine, three ways in):
- Write: one PreToolUse edit handler checks the text the call would leave (Claude `Write` `content`
  and `Edit` `old_string`/`new_string`, OpenCode `write` `content` and `edit` `oldString`/`newString`)
  and blocks before the file changes, so the gate holds in all three tools. A `patch` carries no
  resolved text and falls back to the PostToolUse entry. `[quality] before_write = false` turns it off.
- Edit: one PostToolUse edit handler runs format, lint and the gate on the edited files (Claude
  `Edit`/`Write`, Codex `apply_patch`, OpenCode `edit`/`write`). Claude and Codex get a block
  with the report; OpenCode gets the report appended to the tool result.
- Turn end: the existing turn-end handler checks every changed code file (diff against `HEAD`
  plus untracked), so shell writes are caught. It blocks at most twice in a row; the second block
  tells the agent to list the open findings for the user, and the third stop passes with no text
  (a text at a Claude stop makes the agent go on, which restarts the blocks). Claude and Codex only
  (OpenCode has no Stop block).
- Subagent: SubagentStart records the sha256 of each changed code file; SubagentStop checks the
  files new or changed since then (all changed code files when no start was recorded) and blocks
  the return with the report. Claude and Codex.
- Command: `python .agents-flow/runtime/quality.py scan <paths>` (worktree) and `... pre-commit`
  (staged files). Exit 0 clean, 1 findings, 2 usage error. The `reviewer` runs `scan` on the
  changed files.

Pre-commit hook:
- The installer offers it with one question; `--yes` does not install it and the report lists
  the offer; `update` asks only when it is missing and not declined.
- Path: `git rev-parse --git-path hooks` + `/pre-commit` (honors `core.hooksPath` and worktrees).
  It is never versioned: a hooks folder inside the work tree that git does not ignore (for
  example `.husky/`) is treated like an existing hook.
- Kit hook text: a `sh` script with the marker line `# agents-flow:pre-commit` that runs
  `"<absolute python>" .agents-flow/runtime/quality.py pre-commit`. Each machine runs `update`,
  which rewrites it when the Python path in `machine.json` changes.
- An existing hook is never overwritten: the plan prints the line to add (with the manifest
  `python` command, since that file may be versioned), the manifest marks it `manual`, `status`
  checks the line is present. A hooks folder outside the target is also `manual`.
- `uninstall` deletes the hook only when it has the marker; for `manual` it prints the line to
  remove.

## Installer
Entry and commands:
- `python scripts/agents_flow.py install|update|uninstall|status --target <dir>`, run from the
  clone. `scripts/render.py` stays a dev tool. Python 3.11 or newer for the installer and the
  vendored hooks (`requires-python` and the ruff target say the same). `uvx` waits for a remote
  (it needs a build backend and `kit/` inside the package).
- `install` and `update` print the plan, then ask. Plan actions: `create`, `change` (with a short
  diff), `skip` (equal), `remove`, `conflict`, `manual` (snippet the user adds). `--dry-run`
  only prints; `--yes` applies without asking and takes every default.
- Tools: from `.claude/`, `.codex/`, `.opencode/` and the executables on PATH; `--tools`
  overrides; none found → ask.
- Git check: the installer stops when a file it will change has uncommitted changes and names
  it; `--force` skips the check.
- Order: check every path and parse every merged result, then write the files, then write the
  manifest last. A rerun after a failure is safe.
- `status`: installed and clone kit versions, edited or missing kit files, another machine,
  missing manual snippets, a missing or stale pre-commit hook (or its missing manual line), bad
  config keys. Exit 0 clean, 1 drift.

Manifest (`.agents-flow/manifest.json`, committed; one read/write module
`agents_flow/install/manifest.py`; JSON, UTF-8 without BOM, sorted keys):
- `format_version` (integer, now `1`); `kit` {`version` (package version), `commit` (clone
  commit), `dirty` (bool)}; `tools` (list); `python` (the command the launchers and safe commands
  use, for example `python3`); `declined` (ids `<kind>:<key>:<value>` of offers the user said no
  to; `update` does not ask them again; absent means empty); `quality_baseline` (commit id or
  empty, see "Quality gate"); `pre_commit` (`kit` | `manual`; absent when not installed). The
  pre-commit hook is not in `files`: its text holds a machine path.
- `files`: project-relative path → sha256 of the whole file the kit wrote.
- `shared`: project-relative path → {`kind`: `json` | `toml` | `markers` | `manual`, `created`
  (bool: the kit created the file), `entries` (what the kit wrote: list of {`pointer` (JSON
  pointer to a key or an array), `value`, and `in_array: true` only when the value is one owned
  item of that array}), `choices` (pointer → `user` | `kit`, the user's conflict choices)}.
- The manifest decides ownership. `update` removes the entries the kit wrote before and no
  longer writes, and puts back a kit entry the user deleted (shown in the plan). Dev installs
  made before the manifest are not migrated.
- A kit file the user edited (hash differs) is a conflict with a diff: keep yours (default) or
  take the kit's. `--yes` keeps yours and reports it. No side files.
- `.agents-flow/state/pending.json` (git-ignored, same module): `format_version`, `created` (the
  shared files an unfinished run created). Apply writes it before any write and clears it after
  the manifest, so a rerun knows what it created.
- `.agents-flow/state/machine.json` (git-ignored, same module): `format_version`, `python_path`
  (absolute), `project_root` (absolute). Codex hook commands use them. `status` flags a
  different machine; `update` regenerates the machine paths.
- `.codex/hooks.json` holds absolute paths: the kit git-ignores it when it creates it; each
  machine runs `update`. A tracked file stays tracked, with a warning.

Merges into user files (`agents_flow/install/merge/`):
- `AGENTS.md`: the kit text between `<!-- agents-flow:begin -->` and `<!-- agents-flow:end -->`
  at the top; the project text stays below. The plan warns above 32 KiB (Codex cuts the end).
- `CLAUDE.md`: created as `@AGENTS.md`, or `@AGENTS.md` is added as its first line. A project
  with only a `CLAUDE.md` with content gets an offer to move that content into `AGENTS.md` below
  the block (OpenCode ignores `CLAUDE.md` when `AGENTS.md` exists).
- `.gitignore`: a block between `# agents-flow:begin` and `# agents-flow:end` lines.
- Tool configs (JSON, TOML): a project value that differs from a kit value is a conflict, not an
  error; the plan shows what the user loses; the default keeps the user's value; the choice goes
  to the manifest. A Codex `[sandbox_workspace_write]` table takes the kit key inside it.
- JSONC, or JSON with comments, is not rewritten: the plan prints the snippet, the manifest marks
  the file `manual`, `status` checks it.
- Every merged result is parsed back before any write (`json`, `tomllib`, markers). A rewrite
  keeps indent, key order, line endings and the absence of a BOM.

Project choices at install:
- `install` runs `repo_map`; found test, lint and format commands and migration folders the kit
  globs miss are offered one by one with `file:line`. `--yes` accepts none and lists them in the
  report. `update` offers only new ones.
- One model offer: keep the default tiers, or set `[tiers.<tool>]`. `--yes` keeps the defaults.
- Pre-commit offer (see "Quality gate"); declined id `quality:pre-commit:hook`.
- OpenCode config: the kit owns `default_agent = "orchestrator"` and
  `agents.<build|plan|general|explore>.disabled = true` in the project `opencode.json`; a different
  project value is a conflict (default: keep it). One cleanup offer removes what the project
  repeats from the global config (`$XDG_CONFIG_HOME/opencode` or `~/.config/opencode`): a
  `provider.<id>` the global also defines, and a `model` equal to the global one. A provider only
  the project defines is never offered. Declined id `opencode:cleanup`; removed keys are not
  owned, so `uninstall` does not restore them. A project provider with an inline `apiKey` (not
  `{env:...}`) gets a warning under the plan. A JSONC file gets only the warning.
- English question, asked once: check that names, comments and docstrings are English. Yes writes
  `[quality] english = true`; no is declined id `quality:english:true`. `--yes` keeps it off and
  lists it in the report.

Uninstall:
- Removes the kit files (asks for edited ones), the kit entries in shared files, the `AGENTS.md`
  block, `runtime/`, `state/`, `rules/`, `rules.toml`, the marked pre-commit hook and the
  manifest. Keeps `docs/` and
  `.agents-flow/config.toml`. A shared file the kit created and left empty is deleted.

## Hook capabilities
Checked 2026-11-25 against the current docs (Sources: Claude Code hooks, Codex hooks, OpenCode
server plugins). "Not documented" means the docs say nothing; the kit treats it as unsupported.

How each tool calls a hook:
- **Claude Code:** `hooks.<Event>[].{matcher, hooks[].{type: "command", command, timeout}}` in
  `.claude/settings.json`. Payload is one JSON object on stdin. Exit 0: stdout is parsed as JSON
  when it is one object and nothing else. Exit 2: blocking error, stderr is the reason. Other
  codes: non-blocking error. Output: top-level `decision: "block"` + `reason`, `continue`,
  `stopReason`, `systemMessage`; `hookSpecificOutput.{hookEventName, ...}` per event.
- **Codex:** same three-level shape in `.codex/hooks.json` (or `[hooks]` in `config.toml`);
  project hooks run only after the user trusts them (`/hooks`). Payload on stdin. Exit 0 with no
  output: continue. Exit 2: block, stderr is the reason. Other codes: not documented.
  Unsupported output fields make the hook fail and the tool call continues.
- **OpenCode:** no command hooks. A V2 plugin (`.opencode/plugins/<id>/index.ts`,
  `Plugin.define({id, setup(ctx)})`) registers in-process callbacks that mutate one event object:
  `ctx.tool.hook("execute.before"|"execute.after")`, `ctx.permission.hook("evaluate")`,
  `ctx.session.hook("prompt"|"context"|"compaction")`, `ctx.event.subscribe()` (for example
  `session.idle`). Throwing in `execute.before` blocks the call. The kit ships a thin shim that
  sends each hook to the Python runner with its own JSON payload
  (`agents_flow/hooks/adapters/opencode.py`); V2 has no `$` helper, the shim manages the process
  itself. Every tool call runs two hooks, so a process per hook cost about 150 ms each (warm,
  measured 2026-12-01), 300 ms per tool call. The shim therefore keeps one runner up (below).

Hook worker (OpenCode shim; `agents_flow/hooks/worker.py`):
- Transport: `run.py --worker` reads newline-delimited JSON on stdin and writes one line per
  request on stdout. Request `{"id", "tool", "payload"}`, where `payload` is the raw hook JSON
  text; response `{"id", "reply"}`, where `reply` is exactly what `run.py <tool>` prints for that
  payload, so the shim keeps one reply parser. Requests are served in order; the shim matches
  replies by id. A malformed request or a hook that raises gets an empty reply (allow) and the
  worker goes on. Logs and stray prints go to stderr. End of stdin exits with code 0.
- Start: the shim starts the worker in `setup`, one per plugin instance, kept for the session.
- Timeout: 10 s per hook. A timed-out hook runs in a single spawn (`run.py opencode`), the old
  path, which stays as the fallback; the worker keeps serving the others. Three timeouts kill the
  worker, so a runner stuck on one request is replaced instead of kept.
- Restart: a worker that exits sends its pending hooks to the fallback and restarts after 0.5, 2,
  8 and 30 s. A successful reply resets the count, so scattered failures do not use it up; after
  the fifth failure without a reply the shim stops restarting it and every hook spawns its own
  process for the rest of the session. Hooks that arrive while no worker is up spawn too.
- Dispose: the plugin's cleanup closes the worker's stdin (clean exit) and kills it after 1 s.
- A kit `update` takes effect in OpenCode after a restart: the worker, like the plugin, keeps the
  code it loaded.

Common payload fields:
- Claude Code: `session_id`, `transcript_path`, `cwd`, `permission_mode`, `hook_event_name`;
  `agent_id`, `agent_type` when the hook fires inside a subagent or `--agent` session.
- Codex: `session_id` (the parent id inside subagents), `transcript_path` (not a stable
  interface), `cwd`, `hook_event_name`, `model`, `turn_id`, `permission_mode`.
- OpenCode: `sessionID` on permission and session hooks; `agent` on `evaluate` (optional) and
  `context`; tool hooks document only `tool`, `input`, `status`, `result`, `error`.

| Event (kit) | Tool | Block | Ask | Rewrite input | Replace output | Inject context | Agent name |
|---|---|---|---|---|---|---|---|
| PreToolUse | Claude | `permissionDecision: "deny"` | `"ask"` | `updatedInput` (whole object) | — | `additionalContext` | `agent_type`; Agent call: `tool_input.subagent_type` |
| PreToolUse | Codex | `"deny"` or exit 2 | no (`"ask"` fails the hook) | `updatedInput` with `"allow"` | — | `additionalContext` | no |
| PreToolUse | OpenCode | throw in `execute.before` | `evaluate` sets `effect: "ask"` | mutate `event.input` | — | no | `evaluate.agent` only |
| PostToolUse | Claude | `decision: "block"` (tool already ran) | — | — | `updatedToolOutput` | `additionalContext` | `agent_type` |
| PostToolUse | Codex | `decision: "block"` | — | — | only via block: `reason` replaces the result | `additionalContext` | no |
| PostToolUse | OpenCode | no | — | — | mutate `event.result` | no | not documented |
| Stop | Claude | `decision: "block"` (agent continues) | — | — | — | `additionalContext` | main |
| Stop | Codex | `decision: "block"` (`reason` becomes a new prompt) | — | — | — | no | main |
| Stop | OpenCode | no; `session.idle` is an event only | — | — | — | no | — |
| SubagentStop | Claude | `decision: "block"` (reason goes to the subagent) | — | — | — | `additionalContext` | `agent_type` |
| SubagentStop | Codex | `decision: "block"` | — | — | — | no | `agent_type` |
| SubagentStop | OpenCode | no event; the kit maps `execute.after` of the subagent tool and replaces its result | — | — | — | — | `input.subagent_type` (not documented) |
| SessionStart | Claude | no | — | — | — | `additionalContext` or stdout | `agent_type` with `--agent` |
| SessionStart | Codex | no | — | — | — | `additionalContext` or stdout | no |
| SessionStart | OpenCode | no event | — | — | — | `context` hook: `event.system` | `context.agent` |
| PreCompact | Claude | exit 2 or `decision: "block"` | — | — | — | stdout = summary instructions | no |
| PreCompact | Codex | `continue: false` | — | — | — | no | no |
| PreCompact | OpenCode | no | — | — | — | `compaction` hook: `event.system`, or set `result` | `agent` not on this hook |
| UserPromptSubmit | Claude | `decision: "block"` | — | no | — | `additionalContext` or stdout | — |
| UserPromptSubmit | Codex | `decision: "block"` or exit 2 | — | no | — | `additionalContext` or stdout | — |
| UserPromptSubmit | OpenCode | no ("no typed rejection API") | — | mutate `event.prompt.text` | — | add text or files | — |
| SubagentStart | Codex | no (the kit only records the run) | — | — | — | — | `agent_type`, `agent_id` |
| PostModelRequest | Codex | no (the kit only sums `token_usage`) | — | — | — | — | no |

Event fields the kit reads:
- PreToolUse: `tool_name`, `tool_input`, `tool_use_id` (Claude, Codex); `tool`, `input` (OpenCode).
- PostToolUse: adds `tool_response` (Claude, Codex; a failed Claude call gives a string);
  `status` (`completed`|`error`), `result` (a shell call has its exit code in
  `result.metadata.exit`), `error` (OpenCode).
- Stop: `stop_hook_active`, `last_assistant_message` (Claude, Codex).
- SubagentStop: adds `agent_id`, `agent_type`, `agent_transcript_path` (Claude, Codex).
- SessionStart: `source` (`startup|resume|clear|compact`, Codex adds `fork`).
- PreCompact: `trigger` (`manual|auto`); Claude adds `custom_instructions`.
- UserPromptSubmit: `prompt`.

Tool names the adapters map: Claude `Bash`, `PowerShell`, `Read`, `Edit`, `Write`, `Grep`,
`Glob`, `Agent` (input `prompt`, `subagent_type`); Codex `Bash` (also `exec_command`),
`apply_patch` (input `command` holds the patch), `Agent` (`spawn_agent`; input fields not
documented); OpenCode `shell`, `read` (`filePath`), `edit`, `write`, `grep`, `glob`, `subagent`
(input fields not documented).

Neutral rules the runtime applies:
- A decision a tool cannot express degrades: ask → block → inject → allow. Rewrite input degrades
  to allow; replace output degrades to inject.
- A rewrite returns `allow` in Claude and Codex, which skips the native permission prompt. Rewrite
  only commands the native rules would allow.
- A hook that fails (bad payload, bad config) writes one line to stderr and allows the call.
  A handler that raises is logged the same way and counts as allow.
- Several handlers on one event: the most severe decision wins (block > ask > rewrite or replace
  output > inject > allow); injected texts join in handler order.
- Each hook package exports its own handler map; `agents_flow/hooks/registry.py` joins them.
- Session state saves under a lock file and merges only the changed keys, so parallel hooks of
  one session keep each other's updates.

## Layout
- `kit/`: content copied into target projects: `AGENTS.md`, `agents/`, `partials/`, `skills/`,
  `rules/` (path-scoped rules), `permissions/` (`rules.toml`, rendered into each tool config by
  the installer).
- `agents_flow/`: Python package. Subpackages: `formats/` (file formats and path globs shared by
  the other packages, including the quality rule ids in `quality_rules.py`; standard library
  only, imports nothing else of `agents_flow`), `definitions/`, `render/`, `install/` (the
  pre-commit hook text, path and checks in `install/pre_commit.py`), `config/`
  (`.agents-flow/config.toml`, project paths including the doc paths, the test pattern format),
  `permissions/` (`rules.toml` reader), `hooks/` (hook logic; each tool config calls these
  modules, so hooks are tested like other code; `hooks/quality/` is the gate engine with
  `rules/` one module per rule), `skill_scripts/` (code the skill launchers call).
- Inside a target project, `.agents-flow/` holds: `runtime/` (the vendored code: `run.py`,
  `quality.py` (scan and pre-commit entry) and
  the `agents_flow` packages that hooks and skill scripts import, without `render/` and
  `definitions/`), `rules.toml` (copy of the permission rules the hooks read), `rules/` (path rule
  sources), `config.toml` (project config), `manifest.json` (what the kit owns, committed),
  `state/` (git-ignored: per-session state, `machine.json`, `pending.json`).
- `scripts/`: thin entry points. `tests/`: mirrors `agents_flow/`.
- `docs/`: this file, `work/` (active stages), `history.md`.

Folders are created by the stage that first uses them.

## Roadmap
- Stage 1: done (see `docs/history.md`).
- Stage 2: done (see `docs/history.md`). Open items carried forward:
  - `config/store.py` imports TOML quoting from `render/serialize.py`; `HookEvent.text` and
    `detail` mean different things per event; the transcript size estimate runs high.
- Stage 3: done (see `docs/history.md`). Decided:
  - Skills: `brainstorm`, `discovery`, `clarify`, `prd`, `constitution`, `autonomous`.
  - Target project docs: `docs/product.md` (one PRD per project, about one page, feature backlog
    `F1…Fn` with status; it evolves) and `docs/constitution.md` (at most 15 checkable articles
    `C1…Cn`; planner and reviewer read it only when needed). `planner` writes both.
  - Brainstorm writes nothing. Its approved conclusions go into the work file spec or the PRD.
  - Discovery onboards an existing repository once: scouts map the code, planner drafts the PRD
    and the constitution for user approval.
  - Clarify and brainstorm run in the main agent, because subagents cannot talk to the user. They
    ask until no ambiguity is left, at most 10 direct questions per round, each with one
    recommended option.
  - Flow scales with request size: trivial fix (no file), small task (one clarify round, spec and
    tasks), feature (full flow), new project (brainstorm, PRD, constitution, then features). The
    main agent picks the class with fixed criteria in `kit/AGENTS.md`.
  - Autonomous run: runs every approved task, parks blocked tasks (D3 marker) and asks all parked
    questions at the end. A Stop hook blocks once while open, non-parked tasks are left, only in a session that asked for
    the run (prompt names the skill, or the session loads it).
  - SessionStart adds a phase hint when `docs/product.md` is missing; a PostToolUse check
    validates the work file format.
  - One work file per session. A request outside the active work file becomes a new work file and a
    new session (opened automatically where the tool allows it, else a ready command for the user).
- Stage 4: done (see `docs/history.md`). Facts from the real runs:
  - Claude applies project `permissions.allow` only after the user trusts the folder (`claude -p`
    never shows the trust dialog); `deny` and `ask` apply at once. A secret exception must use the
    project-root form `Read(!/<glob>)`; `Read(!./<glob>)` carves nothing out.
  - Codex honors `sandbox_mode` from a trusted project's `.codex/config.toml`; `codex exec`
    forces `approval: never`, so `approval_policy` was checked only by parse. The hook deny beats
    the native ask in Claude and Codex.
  - OpenCode V2 tool results are `{output, content: [{type, text}]}`; the shim appends text to
    `content`. Its read input field is `path`.
  - Path rules also reset on PreCompact (OpenCode has no compact source). The line cap is the rule
    body cap plus its title line.
  Open items:
  - A shell write to a migration path (for example `Set-Content db/migrations/0002.sql`) passes
    the decision gate in every tool; only edit tools are gated.
  - Neutral package for formats now inside `hooks/` (`path_globs`, `constitution_format`,
    `work_file`, `work_format`), which `definitions/` and `skill_scripts/` import.
  - `.agents-flow/hooks/` also holds `skill_scripts/`; rename the folder or document it.
  - One module for the literal test pattern (`skill_scripts/repo/proposal.py` writes it,
    `permissions/approved_commands.py` reads it back); one module for doc paths.
  - `[safe_commands]` lists the launchers by hand; the installer could generate them.
- Stage 5: done (see `docs/history.md`). Shell writes in the decision gate,
  `.agents-flow/runtime/` layout, `formats/` package, one source for doc paths and the test
  pattern (bounds that also match `./gradlew test`), shell file reads exempt from the output
  filter. Facts from the real runs:
  - Codex with project `approval_policy = "on-request"` asks before a command leaves the network
    sandbox (checked interactively by the user).
  - A dev install over an old layout keeps the old hook entries, because the kit recognizes its
    entries by the entry script path. The installer's manifest must own these entries.
  - A work file with `Mode: autonomous` pulls a new session into the run: the gate text and the
    SessionStart hint lead it to load the `autonomous` skill, and the Stop hook then holds it.
    This is by design; keep scratch work files interactive unless the test needs the mode.
  Moved to the installer: `[safe_commands]` generation.
- Stage 6: done (see `docs/history.md`). The full installer (see "Installer"). Facts from the
  real runs (a copy of a real project with its own `AGENTS.md` and `.claude/settings.json`):
  - Claude and OpenCode load the kit after `install`; the hooks run, push and `.env` are gated;
    `update` after a kit change rewrites only the changed files; `uninstall` leaves no kit file.
  - Codex loads agents and skills at once; its rules apply after project trust, its hooks after
    the user approves them in `/hooks` (then the hook blocks push and shell reads of `.env`).
    `.codex/hooks.json` and `machine.json` are git-ignored, so a fresh clone runs `update`, which
    recreates only those two files.
  - A kit `AGENTS.md` checked out with CRLF must be read as LF, or every `update` rewrites the block.
  - Console output on Windows (cp1252) needs `backslashreplace`, or a diff with a BOM crashes.
  Open items:
  - The JSON merge expands one-line arrays and objects to the file's indent; after `uninstall`
    the content is equal but the layout differs (`git diff` shows it).
  - `status` compares clone commit and dirty flag; uncommitted kit changes in the clone read as
    the same version.
  Install facts from stage 2 real runs:
  - Codex runs hooks without the user's PATH: the hook command needs absolute Python and script
    paths, plus a `commandWindows` PowerShell wrapper on Windows. These paths are per machine,
    so the installer regenerates them on each machine.
  - Codex loads project hooks only after project trust and a `/hooks` approval per hook; any
    command change needs a new approval. Its sandbox fails in `%TEMP%`.
  - Tool config JSON is UTF-8 without BOM (Codex rejects a BOM).
- Stage 7: done (see `docs/history.md`). The quality gate (see "Quality gate"). Facts from the real
  runs (a copy of a real project with legacy Python code, kit `update` with the pre-commit hook):
  - Claude, Codex and OpenCode report a new violation right after the edit (Claude and Codex as a
    block; the file stays, since the tool already ran; OpenCode as text in the tool result). An
    edit that does not make a legacy file worse passes in all three.
  - Turn end (Claude, Codex) blocks twice, then ends; the subagent return is blocked in all three.
  - A text at a Claude stop (`additionalContext`) makes the agent go on working, so the pass after
    the blocks carries no text.
  - The pre-commit hook refuses a bad commit from Claude, OpenCode and plain git, and a legacy file
    made worse; `--no-verify` is stopped by the decision gate in all three tools.
  - The Codex sandbox keeps `.git` read-only, so a Codex agent cannot commit at all.
  - The global gate skips projects with `.agents-flow/manifest.json`; `~/.claude/CLAUDE.md` says
    so (D4).
  Open items:
  - The gate assumes the kit root is the git top level (staged and changed paths); a kit in a
    subfolder of a repository (monorepo) is not supported.
  - `--yes` records the pre-commit and English offers as declined, so a later `update` does not
    ask them; the installer asks the English question before the pre-commit one.
- After stage 7, checked in real runs (2026-11-30): OpenCode writes the session state file
  (`ses_<id>.json`). It reports a shell command that exits non-zero as `status: "completed"`;
  the exit code is in `result.metadata.exit`, which the shim now sends as `exit`, so the retry
  limit blocks the third failed run. A real Claude `Skill` call has `tool_input.skill`, a real
  OpenCode call is tool `skill` with `input.id`: both match what the adapters read.
- Stage 9: done (see `docs/history.md`). Found in a real OpenCode run (portfolio-dev): one
  feature held the whole site, one work file had 18 tasks ordered by layer, nothing was visible
  until task 16, and ten finished tasks stayed uncommitted. Fix: feature slices (see "Skill
  scripts").
- Stage 10: done (see `docs/history.md`). Found in the same portfolio-dev run: tasks marked done
  without their listed test files, a `docs/product.md` that broke its format with no hook to see
  it, and pre-compact titles cut mid-word. Fix: trusted marks (see "Skill scripts").
- Stage 11: done (see `docs/history.md`). In the same run the implementer weakened four failing
  tests to pass (a deleted keyboard test, `toBeDefined()` in place of a required attribute check).
  The `tests` path rule already forbade it, but it loads only on test paths. Fix, text only (the
  user chose no hook): the `implementer` rule names the weak forms and says to fix the code or
  return `DECISION_NEEDED`; the `reviewer` checklist makes a weakened test a blocking finding.
  Source: Claude Code best practices (tell the agent not to change the tests in test-driven work).
- Later stage: visibility for the user (Claude status line with context % and cost, token usage
  report per agent, command and retry) and more automations.

## Sources
- Agent Skills: https://agentskills.io/specification
- Claude Code skills: https://code.claude.com/docs/en/skills
- Codex skills: https://learn.chatgpt.com/docs/build-skills
- OpenCode skills: https://opencode.ai/docs/skills/
- AGENTS.md: https://agents.md/
- Claude Code subagents and hooks: https://code.claude.com/docs/en/sub-agents
- Codex agents, skills, hooks: https://learn.chatgpt.com/docs/agent-configuration/subagents
- OpenCode agents, skills, plugins: https://opencode.ai/docs/agents/
- Claude Code permission rules: https://code.claude.com/docs/en/permissions
- Codex rules (execpolicy): https://learn.chatgpt.com/docs/agent-configuration/rules
- OpenCode permissions: https://opencode.ai/docs/permissions/
- Claude Code rules (`.claude/rules/`, `paths`): https://code.claude.com/docs/en/memory
- Claude Code settings and sandbox: https://code.claude.com/docs/en/settings,
  https://code.claude.com/docs/en/settings-reference, https://code.claude.com/docs/en/sandboxing
- Codex sandbox and approval: https://learn.chatgpt.com/docs/codex/sandboxing,
  https://learn.chatgpt.com/docs/codex/permissions, https://learn.chatgpt.com/docs/codex/windows/windows-sandbox,
  https://learn.chatgpt.com/docs/config-file/config-reference
- OpenCode rules and config: https://opencode.ai/docs/rules/, https://opencode.ai/docs/config/
- Skill scripts practice: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices,
  https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills
- Controlled English: https://www.asd-ste100.org/
- Claude Code hooks reference: https://code.claude.com/docs/en/hooks
- Codex hooks: https://learn.chatgpt.com/docs/hooks (redirect from https://developers.openai.com/codex/hooks)
- OpenCode server plugin hooks: https://opencode.ai/docs/build/plugins/server/,
  https://opencode.ai/docs/build/plugins/migrate-v1/
- Context engineering: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- Multi-agent cost: https://www.anthropic.com/engineering/multi-agent-research-system
- Agent scaling limits: https://arxiv.org/abs/2512.08296
- Multi-agent failure modes (MAST): https://arxiv.org/abs/2503.13657
- Message pruning (AgentPrune): https://arxiv.org/abs/2410.02506
- Context rot: https://research.trychroma.com/context-rot
- Writing rules: https://github.com/yzhao062/agent-style
- Output filtering: https://github.com/rtk-ai/rtk
- Tool output design: https://www.anthropic.com/engineering/writing-tools-for-agents
- Token usage practice: https://sebnilsson.com/blog/optimizing-token-usage-for-ai-coding-agents-in-2026,
  https://www.datacamp.com/tutorial/how-to-reduce-token-usage-in-ai-coding-agents
- Output style compression, measured gain: https://github.com/JuliusBrussee/caveman
- Agentic coding practice: https://www.anthropic.com/engineering/claude-code-best-practices
- Long-running agent harness: https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
- Workflow sources: https://github.com/github/spec-kit, https://github.com/obra/superpowers
