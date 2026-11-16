# Commands and operating guide

Run commands from the project you want Parsimony to inspect. Use
`parsimony --cwd /path/to/project --host codex COMMAND ...` to select a project
and host explicitly. Put these global options before commands that forward
arguments to a child, particularly `run`, `compression` and `skillmaster`.

The [generated CLI reference](CLI-REFERENCE.md) lists accepted syntax and
flags. The [configuration guide](CONFIGURATION.md) explains settings and
precedence. Examples here assume `parsimony` is on PATH; from the checkout
root, `python3 -m parsimony` is an alternative with Python 3.10 or newer.

## Discovery and host commands

```sh
parsimony --version
parsimony --help
parsimony learn --help
```

Host choices are `antigravity`, `claude`, `codex`, `copilot`, `cursor`, `grok`,
`hermes`, `opencode` and `pi`. When not selected explicitly, host detection
uses the environment and recent repository state before its fallback.

The plugin exposes `status`, `config`, `mode`, `learn`, `tools`, `loops`,
`stats`, `doctor`, `benchmark` and `repos` as generated host commands:
`/parsimony:NAME` on Claude Code/Copilot, `$parsimony:NAME` on Codex.
Terminal-only commands do not automatically acquire a slash-command entry.
`review`, `audit`, `debt` and `skillmaster` are agent skills, rather than
equivalent Python CLI handlers. Pi's `/parsimony` adapter forwards a typed
argument line to the CLI, retaining quoted IDs and backslashes.

## Inspect status and savings

```sh
parsimony status --explain
parsimony status --json
parsimony stats --json
parsimony loops --limit 20 --json
parsimony doctor
parsimony statusline
```

`status` combines repository learning, tool-pruning and session accounting.
`stats` summarises optimisation measurements; `loops` shows guard activity.
`doctor` checks Python, state access, host installation information and
overlaps. It can probe writability of the state root. `statusline` prints
compact status; add it to the host's status-bar configuration yourself if
desired. Live cost estimates depend on the recorded model and available usage
fields; they are not invoices.

## Change settings and policy

```sh
parsimony config
parsimony config set policy=lite
parsimony config set learning=local --global
parsimony config unset policy
parsimony mode
parsimony mode ultra
parsimony mode default full
```

`config set` and `unset` change trusted Parsimony state. `--global` selects
user-wide settings; otherwise the repository's trusted state is used.
Unsetting a key reveals the next source in precedence rather than necessarily
restoring a built-in default. Environment overrides still win.

`mode LEVEL` applies a coding-policy level to the current session where a
session can be identified. `mode default LEVEL` also saves the default.
Policy levels are `off`, `lite`, `full` and `ultra`; this command does not
change the separate execution-context `mode` configuration key.

## Inspect, retire and restore learned facts

```sh
parsimony learn
parsimony learn forget 'form_repair:run_tests:pytest'
parsimony learn unforget 'form_repair:run_tests:pytest'
```

Use IDs actually printed by `learn`; the example ID may not exist in your
repository. Quote IDs containing spaces. `microskills` and `facts` remain
aliases for `learn`; `show` is the default action.

Forgetting removes the fact from cached future context, saves a retirement
record and prevents the same ID being learned again. Proposed facts are also
checked against the evidence they were retired with; later evidence can still
support a corrected fact. Already delivered model context is not recalled.
`unforget` restores the saved lifecycle record and ordinary injection rules.

An unknown ID makes the request fail without changing the requested layers.
A busy mechanisms lock asks you to retry later. A retirement record missing
its saved fact can be unforgotten, but no fact is restored; the CLI says so.
Older state without a `forgotten` key remains readable. Retirement retains
records on disk and is not a request for secure deletion.

## Inspect tool proposals and apply deliberate changes

```sh
parsimony tools
parsimony tools apply
parsimony tools restore
parsimony tools apply TOOL_NAME
parsimony tools restore TOOL_NAME
```

`tools` defaults to `show`. Applying a proposal writes supported host
configuration and Parsimony's ownership record; restoring removes only the
entries Parsimony added. The unit depends on the host: tools, Codex
capabilities or Copilot MCP server names. A later session sees the change.
`toolprune` and `untool` are aliases.

Protection is rechecked when a proposal is used. Existing user-managed
permission decisions remain outside Parsimony's ownership. Unsupported,
committed, unreadable or redirected configuration can prevent a write;
the refusal should be resolved rather than bypassed by editing ownership data.

`tools refresh-catalog` probes what a fresh supported host session loads.
`tools measure` performs a host-specific request measurement and can launch
agent activity with cost; inspect its output and prerequisites before using it.
`tools apply-pending` is the background worker for explicit `toolprune=auto`
configuration, not an additional default mode.

## Run and inspect output compression

```sh
parsimony run -- git log --oneline -100
parsimony benchmark --json
parsimony benchmark --dry-run -- git status
parsimony compression explain 'git status' --format json
parsimony compression stats --json
```

`run` executes the command, prints eligible compressed output and returns the
command's exit status. It accepts either one shell-command string or separate
arguments, which are shell-quoted by the wrapper. It is intended for finished
text output. The command still performs its normal side effects.

`benchmark` without a command measures the bundled corpus. With a command,
it can execute that command; `--dry-run` only explains routing. Additional
flags include `--show-removed`, `--json` and `--corpus`.

The engine-facing `compression` interface exposes `stats`, `explain`,
`benchmark` and `diagnostics`. Its benchmark takes a quoted command string,
`--format text|json`, `--dry-run`, `--show-removed`, or `--stdin` to process
provided output instead of running the command. Engine statistics and routing
details complement the unified Parsimony summaries.

Automatic hook compression is currently available only where the supported
hook can replace completed output. Failed commands remain uncompressed in
that path. Prefix a command with `PARSIMONY_RAW=1` for raw output. Keep the
original output when investigating a processor or routing problem.

## Diagnostic history

```sh
parsimony diagnostics show RUN_ID
parsimony diagnostics show RUN_ID --diagnostic DIAGNOSTIC_ID
parsimony diagnostics clear
```

Use the opaque IDs printed by diagnostic history. Reading retained details
does not rerun the original command. `clear` deletes the retained snapshots
and resets comparisons. Enable retention explicitly through the diagnostic
settings; turning retention off is not a promise to erase existing files.

## Repositories and earlier sessions

```sh
parsimony repos --json
parsimony repos migrate
parsimony repos merge SOURCE_KEY DESTINATION_KEY
parsimony history
parsimony history import --dry-run
parsimony history import
parsimony repomap
parsimony repomap refresh
```

`repos` lists state identities. `migrate` adopts older layouts. `merge` is for
deliberately combining state; omitting the destination selects the current
repository. Use keys printed by `repos`, not paths. Empty keys, `.`, `..` and
keys containing separators are rejected. Merged state is kept under the
state root's `merged/` area.

`history` reports an import; `import --dry-run` plans it. Actual import folds
eligible earlier Claude Code sessions through the local history path without
model calls or applying a new deny list. Availability and eligibility depend
on the host, existing state and history settings. `--status` requests the
recorded status while using the import syntax.

`repomap` shows the optional repository map and `refresh` rebuilds it. It
requires a configured Python with the optional aider support; it is off by
default. Inspect `doctor` when that interpreter cannot be found.

## Skillmaster

Use `parsimony skillmaster search`, `list`, `show`, `path` and `verify` to
discover and read resources. `ecc` and `exec` explicitly launch optional
upstream tools. Their dependencies, state and external effects are described
in the [Skillmaster guide](SKILLMASTER.md).

## Install, remove and internal workers

`install` and `uninstall` show a plan unless `--yes` is supplied. Repeat
`--agent` or `--rules` to select destinations. `uninstall --purge --yes`
also removes Parsimony's state; it is not just unregistering the plugin.
See the [README installation tables](../README.md#install).

`fold --session ID`, `judge --session ID --job ID`, `history --auto` and
`tools apply-pending` support runtime jobs. Their presence in generated help
does not make them ordinary maintenance prerequisites. They can write state;
the judge can call a model only under the configured controls.

`parsimony --host copilot probe` is a developer experiment that starts real
Copilot sessions. Its `--sessions`, `--model` and `--keep` options control that
experiment. It can make model calls and incur cost, so it is not a general
read-only health check. Use `doctor` for the usual installation check.
