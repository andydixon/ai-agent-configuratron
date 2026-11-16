# Parsimony

Parsimony is a local plugin for AI coding agents that cuts token, compute and tool waste without trading away correctness, security or your permission controls. It is one plugin, with one configuration, one command (`parsimony`), one hook dispatcher, one coding policy and one state directory (`~/.parsimony`).

It combines and adapts three open-source projects:

| Upstream | Licence | What Parsimony takes from it |
|---|---|---|
| [TokenEconomizer](https://github.com/microsoft/TokenEconomizer) (Microsoft) | Apache-2.0 | The runtime: hook dispatcher, host adapters, per-repository state, learned repository facts, tool pruning, failure-loop guard |
| [Token-Saver](https://github.com/ppgranger/token-saver) (ppgranger) | Apache-2.0 | The output compression engine, its processors and diagnostic history |
| [Ponytail](https://github.com/DietrichGebert/ponytail) (Dietrich Gebert) | MIT | The coding policy (the smallest complete change), and the review, audit and debt skills |

What came from where, and what changed, is in [docs/UPSTREAM-MAP.md](docs/UPSTREAM-MAP.md).

**Documentation:** [start here](docs/README.md), [command guide](docs/COMMANDS.md),
[Skillmaster guide](docs/SKILLMASTER.md), [complete catalog](docs/SKILLMASTER-CATALOG.md).

## What it does

- **Coding policy.** At the start of each session, and in each subagent, the agent is told to write the smallest change that solves the whole problem: reuse what exists, add no speculative code, never cut validation, security or error handling, test non-trivial logic, and report what was verified. Levels: `lite`, `full` (default), `ultra`, `off`. Switch for one session with `/parsimony:mode ultra`, or save a default with `/parsimony:mode default lite`.
- **Output compression.** On Claude Code, the output of a noisy, *successful* shell command (test runs, builds, `git log`, package installs, linters and others: 36 processors) is shortened after the command has run. The command itself, its permission check and its exit status are never touched. Errors, failing tests and warnings are kept. Failed commands are never compressed. Prefix a command with `PARSIMONY_RAW=1` to get everything. On other agents, `parsimony run -- <command>` does the same, by choice.
- **Learned repository facts.** Short facts about each repository (its test command, its layout, what failed before) are learned locally from earlier sessions, with no model call, and injected at session start.
- **Tool pruning.** Tools a repository's sessions never use are *proposed* for removal. Nothing changes until you run `/parsimony:tools apply`; `/parsimony:tools restore` gives them back.
- **Failure-loop guard.** A turn stuck repeating the same failure gets one redirect. It never stops your agent; you stay in control.
- **Diagnostic history** (off by default). Repeated failing test runs show only what changed, with details on request.

Parsimony's optimisation runtime makes no network calls of its own and sends no telemetry. It makes no model calls unless you turn on `learning=assisted` or `loopguard_judge=on`; both then run through your agent's own CLI and are counted against the session. Optional Skillmaster tools retain their upstream network and state behaviour when explicitly invoked.

## Skillmaster workflows

The local Skillmaster collections are integrated through one searchable catalog:
357 skills (Andy: 5, ECC: 314, Matt Pocock: 38), 71 specialist agents,
98 commands, and supporting rules, contexts, hooks and scripts. The complete
source snapshots travel with the Python package and plugin bundle, preserving
templates and relative references. They are loaded on demand through the
`skillmaster` skill, rather than adding hundreds of descriptions to each session.

```sh
parsimony skillmaster search security --kind skill
parsimony skillmaster show securityaudit
parsimony skillmaster show matt:skill:engineering/tdd
parsimony skillmaster list --kind agent --json
parsimony skillmaster path ecc:skill:python-patterns
parsimony skillmaster verify
parsimony skillmaster ecc -- catalog          # optional: needs Node and ECC dependencies
```

Use `/parsimony:skillmaster` on Claude Code or `$parsimony:skillmaster` on
Codex to find and follow a workflow. ECC's original CLI is available explicitly
through `skillmaster ecc`; individual catalogued scripts through
`skillmaster exec ID -- ARGS`. These optional tools may require their own
dependencies, external services or host features. No upstream hooks, MCP
servers, installers, rule files or auto-updaters are registered automatically.

Read the [Skillmaster user guide](docs/SKILLMASTER.md) for IDs, filtering,
resource paths, optional tool invocation and exit statuses. The
[complete catalog](docs/SKILLMASTER-CATALOG.md) links every discoverable
component to its source. The [integration review](docs/SKILLMASTER-INTEGRATION.md)
records compatibility boundaries, missing source files and licence notices;
the [maintenance guide](docs/SKILLMASTER-MAINTENANCE.md) covers reviewed updates.

## Install

You need Python 3.10 or newer (standard library only) and a clone of this repository. The agents run the plugin from the clone, so keep it where it is.

```sh
git clone <this repository's URL> parsimony
cd parsimony
python3 -m pip install --user -e .      # optional: puts `parsimony` on your PATH
parsimony install                        # shows what it would do for each agent it finds
parsimony install --yes                  # does it
```

Without the pip step, run `python3 -m parsimony` from the clone instead of `parsimony`.

`parsimony install` uses each agent's own plugin commands and never edits an agent's settings files itself. To do it by hand:

| Agent | Install |
|---|---|
| **Claude Code** | `claude plugin marketplace add "$PWD"` then `claude plugin install parsimony@parsimony` |
| **Codex** | `codex plugin marketplace add "$PWD"` then `codex plugin add parsimony@parsimony`; start Codex, trust the folder and its hooks, then restart it |
| **Copilot CLI** | `copilot plugin marketplace add "$PWD"` then `copilot plugin install parsimony@parsimony` |
| **Grok Build** | `grok plugin marketplace add "$PWD"` then `grok plugin install parsimony` |
| **Pi** | `pi install git:<this repository's URL>`, or `pi -e "$PWD/plugin/pi/parsimony.ts"` |
| **opencode** | `ln -s "$PWD/plugin/opencode/parsimony.ts" ~/.config/opencode/plugins/` |
| **Hermes Agent** | `ln -s "$PWD/plugin/hermes" ~/.hermes/plugins/parsimony`, `hermes plugins enable parsimony`, `hermes gateway restart` |
| **Cursor Agent** | `python3 scripts/build_plugin.py --out ~/.cursor/plugins/local/` |
| **Antigravity CLI** | `python3 scripts/build_plugin.py --out dist/marketplace` then `agy plugin install dist/marketplace/parsimony` |

**Agents without hooks** (Windsurf, Cline, Kiro, Gemini CLI, Cursor's editor rules, GitHub Copilot in the editor, and anything that reads `AGENTS.md`) can still use the coding policy as a project rule file:

```sh
cd your-project
parsimony install --rules agents --rules cursor --yes     # also: windsurf, cline, kiro, gemini, copilot
```

A shared file such as `AGENTS.md` keeps everything outside Parsimony's marked section. A rule file someone else wrote is never overwritten. Ready-made copies are also in [`integrations/rules/`](integrations/rules/).

What each agent supports, and what was verified on which version, is in [docs/HOST-COMPATIBILITY.md](docs/HOST-COMPATIBILITY.md).

**If you already use Ponytail, Token-Saver or TokenEconomizer**, uninstall them: Parsimony replaces all three, and running both would double the policy or compress twice. `parsimony doctor` warns when it finds them.

## Check, update, uninstall

```sh
parsimony doctor          # Python, state, agents, policy, compression engine, overlaps, errors
git pull                  # update; Codex: run `codex plugin add parsimony@parsimony` again
parsimony uninstall --yes             # unregister from every agent found
parsimony uninstall --rules agents --yes   # remove a rule file or section
parsimony uninstall --purge --yes     # also delete ~/.parsimony (learned facts, history, savings)
```

There are no automatic updates.

## Commands

In Claude Code and Copilot `/parsimony:<command>`; in Codex `$parsimony:<command>`; anywhere `parsimony <command>`.

| Command | What it does |
|---|---|
| `status` | What Parsimony learned for this repository, what it did, what sessions cost |
| `config` | Show settings, or `set KEY=VALUE` / `unset KEY` (`--global` for every repository) |
| `mode` | Show or set the policy level; `default LEVEL` saves it |
| `learn` | Show learned facts; `forget ID ...` retires them, `unforget ID ...` restores them |
| `tools` | The tool-pruning proposal; `apply`, `restore` |
| `loops` | What the failure-loop guard saw and did |
| `stats` | Output compression saved, context injected, redirects |
| `doctor` | Check the installation and say what to fix |
| `benchmark` | Measure compression on the bundled corpus, or on one command |
| `repos` | Repositories with state; merge one into another |
| `review`, `audit`, `debt` | Skills: review a change, audit a repository, list `shortcut:` debt (they change nothing) |
| `run -- CMD` | Run a command and print its compressed output (terminal and Codex) |
| `diagnostics show ID` | Details from diagnostic history |
| `skillmaster` | Search, inspect and use the bundled skills, specialist agents, commands and optional tools |
| `install`, `uninstall` | See above |
| `statusline` | One line for a status bar (add it to Claude Code's `statusLine` yourself; plugins cannot) |

`status`, `stats`, `loops` and `repos` take `--json`.

`parsimony learn forget "FACT ID"` removes a fact from future injected context
and prevents it being learned again under the same ID or from the same recorded
evidence. `unforget` restores the saved fact. This retires a fact; its saved
record remains available for restoration and is not erased from disk.

For a container or exported source directory without an origin remote,
`PARSIMONY_REPO=https://github.com/owner/repo` explicitly shares that
repository's learned state. An existing origin remote always takes precedence.

## Configuration

Defaults, in `~/.parsimony/config.json` (user), a repository's `.parsimony.json`, and `PARSIMONY_*` environment variables:

| Setting | Default | Values |
|---|---|---|
| `policy` | `full` | `off`, `lite`, `full`, `ultra` |
| `compression` | `automatic` | `off`, `manual` (only `parsimony run`), `automatic` |
| `learning` | `local` | `off`, `local` (no model calls), `assisted` (also asks a model) |
| `toolprune` | `propose` | `off`, `propose`, `auto` |
| `loopguard` | `nudge` | `off`, `nudge` |
| `loopguard_judge` | `off` | `on` lets the guard ask a model |
| `diagnostics` | `off` | `on` keeps redacted failing-run snapshots, 24 hours and 100 runs by default (at most 168 hours, 1,000 runs) |
| `compression.<setting>` | | The engine's tuning, for example `compression.max_output_bytes` |

Precedence, lowest first: defaults, your user file, the repository's `.parsimony.json`, the repository settings written by `parsimony config set`, then the environment. A repository's `.parsimony.json` comes with the code you clone, so it may only make Parsimony do less than your own settings, and add tool-pruning protections. It cannot turn on model calls, retention, automatic tool removal or anything you turned off, and cannot tune compression; such keys are ignored and reported. `PARSIMONY_DISABLE=1` disables the optimisation runtime; it does not block explicit CLI commands or optional upstream tools.

The [configuration guide](docs/CONFIGURATION.md) explains the controls and
the [generated reference](docs/CONFIGURATION-REFERENCE.md) lists every default,
allowed choice, threshold, compression key and recognised environment mapping.

## Documentation

- [docs/README.md](docs/README.md): documentation index and reading paths
- [docs/COMMANDS.md](docs/COMMANDS.md), [docs/CLI-REFERENCE.md](docs/CLI-REFERENCE.md): operating guide and complete accepted CLI syntax
- [docs/CONFIGURATION.md](docs/CONFIGURATION.md), [docs/CONFIGURATION-REFERENCE.md](docs/CONFIGURATION-REFERENCE.md): settings and generated defaults
- [docs/SKILLMASTER.md](docs/SKILLMASTER.md), [docs/SKILLMASTER-CATALOG.md](docs/SKILLMASTER-CATALOG.md), [docs/SKILLMASTER-MAINTENANCE.md](docs/SKILLMASTER-MAINTENANCE.md): workflows, complete catalog and maintenance
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md): common errors and repair paths
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): how it fits together
- [SECURITY.md](SECURITY.md): threat model and guarantees
- [docs/HOST-COMPATIBILITY.md](docs/HOST-COMPATIBILITY.md): per-agent support and verification
- [docs/BENCHMARKS.md](docs/BENCHMARKS.md): what was measured, and how to reproduce it
- [docs/UPSTREAM-MAP.md](docs/UPSTREAM-MAP.md), [docs/SOURCES_AND_LICENCES.md](docs/SOURCES_AND_LICENCES.md), [docs/UPSTREAM-SYNC.md](docs/UPSTREAM-SYNC.md), [docs/UPSTREAM-UPDATE-PROMPT.md](docs/UPSTREAM-UPDATE-PROMPT.md): provenance and keeping up with upstream

## Development

```sh
python3 -m venv .venv && .venv/bin/pip install -e . pytest
.venv/bin/python -m pytest                       # the whole suite
.venv/bin/python scripts/generate_plugin.py      # regenerate manifests, hooks, commands, rules
.venv/bin/python scripts/generate_plugin.py --check
.venv/bin/python scripts/document_reference.py   # regenerate catalog, CLI and settings references
.venv/bin/python scripts/document_reference.py --check
```

Never edit a generated file by hand: change `scripts/generate_plugin.py` and regenerate.

For generated documentation, change the parser, resolver or catalog source as
appropriate and run `scripts/document_reference.py`. Preserve the supplied
Skillmaster resources through the reviewed import process rather than editing
upstream instruction files to change Parsimony's documentation.

## Licence

Parsimony's original code is licensed under the GNU Affero General Public License v3.0 or later ([LICENSE](LICENSE)). Code adapted from TokenEconomizer and Token-Saver remains under Apache-2.0, and text adapted from Ponytail under MIT; their licences are in [LICENSES/](LICENSES/) and the details are in [docs/SOURCES_AND_LICENCES.md](docs/SOURCES_AND_LICENCES.md). The optimisation runtime's SPDX expression is `AGPL-3.0-or-later AND Apache-2.0 AND MIT`. The preserved Skillmaster snapshots have incomplete licence provenance, recorded in that document; the runtime's expression does not supply their missing notices or licence grants.
