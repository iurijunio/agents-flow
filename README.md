# agents-flow

An agent kit for Claude Code, OpenAI Codex CLI and OpenCode. One command installs it into a
software project. It makes AI coding work cheaper in tokens, quieter and safer:

- Six subagents (`scout`, `planner`, `implementer`, `verifier`, `reviewer`, `advisor`), an
  OpenCode main agent (`orchestrator`) and six workflow skills (`brainstorm`, `discovery`,
  `clarify`, `prd`, `constitution`, `autonomous`).
- Native permission rules plus hooks: push, branch changes, new dependencies, deletes,
  migrations and `git commit --no-verify` wait for your approval; force push and secret reads
  are blocked.
- Hooks that filter long command output, cap retries and reply size, and catch junk files.
- A quality gate on file, function and parameter size, with a no-worse rule for legacy code.
- One work file per task (`docs/work/`), deleted when the task is done.

## Requirements
- Python 3.11 or newer (standard library only).
- Git. The project should be a git repository: the installer refuses to change files with
  uncommitted changes, and the quality gate compares with `HEAD`.
- At least one of Claude Code, Codex CLI or OpenCode.

## Install
Clone this repository, then run the installer from the clone. `--target` is the project folder.

```
git clone <this repository> agents-flow
cd agents-flow
python scripts/agents_flow.py install --target <project> --dry-run
python scripts/agents_flow.py install --target <project>
```

`--dry-run` prints the plan and writes nothing. Without it, the installer prints the plan (each
file to create, change or skip, with a short diff), asks, and then writes. Commit or stash your
work first.

### From the project folder

`--target` is required, but `.` means the current folder. Run it from the project root, with
`<clone>` as the path of your agents-flow clone:

```
python <clone>/scripts/agents_flow.py install --target . --dry-run
python <clone>/scripts/agents_flow.py install --target .
```

During `install` the installer asks:
- the test, lint and format commands and the migration folders it found, one by one;
- the model for each tier (keep the defaults, or choose);
- whether to add the git pre-commit hook (the quality gate on staged code);
- whether names, comments and docstrings must be in English.

Options:

| Option | Effect |
|---|---|
| `--dry-run` | Print the plan; write nothing. |
| `--yes` | Apply without asking; keep every default and accept no offer. |
| `--tools claude,codex,opencode` | Install for these tools only (default: detected from `.claude/`, `.codex/`, `.opencode/` and PATH). |
| `--python <cmd>` | Python command the hooks and skill launchers use. |
| `--force` | Go on when files the installer changes have uncommitted changes. |

### Existing project
1. Commit your work, then run `install --dry-run` and read the plan.
2. Run `install`. Your files stay yours:
   - `AGENTS.md`: the kit text goes at the top, between `<!-- agents-flow:begin -->` and
     `<!-- agents-flow:end -->`. Your text stays below it.
   - `CLAUDE.md`: gets `@AGENTS.md` as its first line. If you have only a `CLAUDE.md`, the
     installer offers to move its text into `AGENTS.md`.
   - Tool configs (`.claude/settings.json`, `.codex/config.toml`, `opencode.json`): the kit adds
     its entries. Where your value differs from the kit's, your value is kept by default and the
     plan shows what you lose. A file with comments (JSONC) is not rewritten: the plan prints the
     snippet to add.
   - `.gitignore`: one block between `# agents-flow:begin` and `# agents-flow:end`.
3. Legacy code: the installer records the current commit as the quality baseline. Files
   created after it must meet every limit. Files that existed before it may be edited, but an
   edit may not add a violation or make one worse.
4. Open the project in your tool (see "First run per tool") and start with `discovery`: it maps
   the code and drafts `docs/product.md` and `docs/constitution.md` for your approval.
5. Review the diff and commit, including `.agents-flow/manifest.json`.

### New project
1. Create the folder, run `git init`, and make a first commit (a `README.md` is enough).
2. Run `install`. With no baseline commit, every file is checked by the quality gate.
3. Open the project in your tool and start with `brainstorm`: questions and two or three
   approaches, nothing written. Then `prd` writes `docs/product.md` (one page, a feature backlog
   F1…Fn) and `constitution` writes `docs/constitution.md` (at most 15 checkable rules).
4. Each feature then goes through `clarify`, a work file, your approval, build and review.

Call a skill the way your tool does (Claude Code `/brainstorm`, Codex `$brainstorm`), or ask the
agent for it by name.

## First run per tool
- **Claude Code:** trust the folder when Claude asks. Project `allow` rules apply only after
  that; `ask` and `deny` rules apply at once.
- **Codex CLI:** trust the project, then open `/hooks` and approve each kit hook. Codex asks
  again after any hook change. `.codex/hooks.json` holds machine paths, so it is git-ignored.
- **OpenCode:** no extra step. The kit plugin in `.opencode/plugins/agents-flow/` runs the hooks.
  The kit `orchestrator` is the default agent and the built-in `build`, `plan`, `general` and
  `explore` are off. It never edits: each `implementer` call shows an approval box (use "Allow
  once"; "Allow always" turns the box off for the project). The installer also offers to remove
  providers and a `model` that repeat your global OpenCode config, and warns about API keys
  written in `opencode.json`.
  It keeps one Python hook worker up for the session; when the worker fails or times out, the
  hook runs in its own Python process as before.
  A write or edit is checked before it lands, in all three tools: the gate blocks the call, so a
  violation never reaches the disk. Text that cannot be known before the call (a patch) still gets
  the post-tool check, and the pre-commit hook is the last check.

## After install
| Command | When |
|---|---|
| `install`, `update`, `uninstall`, `status` | All take `--target <project>`, run from the clone. |
| `update` | After `git pull` in the clone, or in a fresh clone of the project on another machine. It rewrites only what changed and regenerates machine paths. |
| `status` | Shows edited or missing kit files, another machine, missing snippets or pre-commit hook, bad config keys. Exit 1 when something drifted. |
| `uninstall` | Removes the kit files and entries, the `AGENTS.md` block and the marked pre-commit hook. Keeps `docs/` and `.agents-flow/config.toml`. |

A kit file you edited is a conflict on `update`: the default keeps your version.

## Project config
`.agents-flow/config.toml` is yours. The installer writes only what you accept and `uninstall`
keeps it. A missing key means the default. Main keys:

```toml
[quality]
enabled = true        # the whole gate
before_write = true   # check the text before the write lands
file_lines = 500
function_lines = 40
test_function_lines = 60
params = 5
english = false
off = []              # quality rule ids to turn off

[permissions]
off = []              # permission rule ids to turn off; "force-push" cannot be turned off
secrets_add = []      # more secret globs
secrets_except = []   # globs that are not secrets

[tiers.claude]        # model per tier: fast, default, strong
default = "opus"

[format]              # extension -> command with {path}, run after an edit
ts = "prettier --write {path}"

[lint]                # extension -> command with {path}, reports only, run after an edit
ts = "eslint {path}"

[lint_stdin]          # extension -> command that reads the file text from stdin
ts = "eslint --stdin --stdin-filename {path} --format json"
```

`[lint_stdin]` is the gate source for languages the built-in rules do not parse. It runs on the
text before the write, so a broken TypeScript file never reaches the disk. Only errors (severity 2)
block; warnings are ignored. A missing tool, a timeout or output that does not parse gives no
finding, so a misconfigured linter never blocks an edit. ESLint is the reference; the same shape
works for `ruff check --stdin-filename {path} -` or `golangci-lint run --stdin`.

Quality rule ids: `file-lines`, `function-lines`, `params`, `swallowed-except`, `private-use`,
`import-alias`, `english`. `private-use` and `import-alias` are off by default; `english` is opt-in.
Permission rule ids: `push`, `branch`, `dependency`, `delete`,
`migration`, `schema`, `no-verify`. `status` names a bad key and its line. The full list is in
`docs/design.md`.

## Limits
- The kit must be installed at the root of the git repository. A kit in a subfolder of a
  repository (monorepo) is not supported.
- A Codex agent cannot commit: the Codex sandbox keeps `.git` read-only.
- Install only from a clone for now; there is no package on PyPI.
- OpenCode merges agents of the same name: a global `orchestrator` agent adds its permission
  rules to the kit one, and a global `shell` deny blocks the kit skill scripts.

## Development
See `AGENTS.md` (commands, code map, rules) and `docs/design.md` (design and roadmap).
