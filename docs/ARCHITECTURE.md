# Architecture

Parsimony is one Python package (`parsimony/`, standard library only) and one plugin directory (`plugin/`) that every agent loads. The plugin holds manifests, hook files, two shell launchers and a few small adapters. The work happens in the package.

```
agent ──hook JSON──▶ plugin/scripts/parsimony-hook ──▶ bootstrap.py ──▶ parsimony.runtime.hook.run
                                                                         │
                         host adapter (runtime/hosts.py) ◀───────────────┤ which agent, payload shape
                         configuration (runtime/config.py) ◀─────────────┤ one resolver
                         controller (runtime/controller.py) ◀────────────┤ policy, facts, tools, loop guard
                         compression (compression/posthoc.py) ◀──────────┘ after the controller
agent ◀──hook JSON (one object; `{}` on any error)───────────────────────┘
```

## Components

| Package | Origin | Role |
|---|---|---|
| `parsimony/runtime/` | TokenEconomizer `tokeneconomizer/plugin/` | Hook entry point, host adapters for nine agents, controller, per-session locking and queueing (`hookqueue`), folding finished sessions into what is learned, the deny-list writer, model side calls, CLI, installer |
| `parsimony/policy/` | Ponytail | The coding policy text (`POLICY.md`), level filtering, session mode commands, rule-file rendering |
| `parsimony/compression/` | Token-Saver `src/` | Compression engine, 36 processors, command eligibility policy, diagnostic history (Delta), savings tracker; `posthoc.py` (new) compresses finished output |
| `parsimony/microskills/` | TokenEconomizer | Learned repository facts: local (`envfacts`) and model-assisted (`distiller`) |
| `parsimony/toolprune/` | TokenEconomizer | Which tools a repository's sessions use, and what to propose leaving out |
| `parsimony/loopguard/` | TokenEconomizer | Turn tracking, the envelope of a usual turn, the deterministic backstop and the optional judge |
| `parsimony/trace/` | TokenEconomizer | Reading each agent's session logs |
| `plugin/` | TokenEconomizer `plugin/`, regenerated | Manifests, hook files, launchers, slash commands, Codex skills, shared skills, Pi, opencode and Hermes adapters |
| `scripts/generate_plugin.py` | new | Writes every manifest, hook file, command and rule file from one specification |
| `parsimony/skillmaster/` | new catalog and CLI; three preserved Skillmaster snapshots | On-demand workflows, resources and explicit execution of optional upstream tools; never part of hook dispatch |

The mechanisms (`microskills`, `toolprune`, `loopguard`, `trace`) never import the runtime; a test enforces that layering.

Skillmaster's `catalog.json` provides namespaced discovery without importing
upstream modules. `snapshot.json` records the original bytes, executable flags
and source findings. Source trees under `skillmaster/sources/` are package data,
excluded from Python package discovery. `setup.py` enumerates resources so
upstream dot-directories also ship. The existing bundle builder carries the
whole package into `plugin/lib/`. The shared `skillmaster` skill is generated
into Codex's skill directory and exposed to Pi through its package manifest.

Only explicit `skillmaster ecc` or `skillmaster exec` calls launch upstream
programs. They receive argument arrays, the caller's working repository and
their own source root. Their dependencies, state and network behaviour remain
upstream-specific; they do not replace Parsimony's configuration or lifecycle.

```mermaid
flowchart TD
    U[User or agent] --> R[Shared Skillmaster router]
    U --> C[Catalog CLI]
    R --> C
    C --> J[catalog.json]
    C --> I[show or path]
    I --> S[Preserved source and resources]
    C --> V[verify listed bytes]
    V --> M[snapshot.json]
    V --> S
    C --> E[Explicit ecc or exec]
    E --> P[Child process in target repository]
    P --> O[Upstream dependencies, services and state]
```

The source root identifies where instructions and helpers live; the target
working directory identifies which project a selected tool operates on.
These must not be conflated. The bridge changes source-root variables only in
the child environment and does not rewrite arbitrary paths in a workflow.

The catalog module's internal entry points are:

| Function | Contract |
|---|---|
| `catalog()` | Read and return the catalog's entry list |
| `search(query, source, kind)` | Filter entries by optional source/kind and all query substrings |
| `resolve(identifier)` | Resolve an exact ID first, otherwise a unique bare name; raise `ValueError` for absence or ambiguity |
| `resource_path(relative)` | Resolve an existing file within the source tree; reject escaping or missing paths |
| `verify()` | Return descriptions of listed resources whose bytes are changed or missing |
| `execute(path, source, argv, cwd)` | Launch through a supported interpreter, inherit I/O and return the normalised child status; caller must supply a validated script path |
| `main(argv, cwd)` | Parse catalog actions and enforce their reading/execution distinction |

These helpers are implementation interfaces, not a separately versioned public
SDK. Resource schemas, importer behaviour and release validation are detailed
in [SKILLMASTER-MAINTENANCE.md](SKILLMASTER-MAINTENANCE.md). Full workflow
instructions are reached through the [generated catalog](SKILLMASTER-CATALOG.md).

## One hook call

1. **Launch.** The agent runs `plugin/scripts/parsimony-hook` (with `--host` where the payload does not identify the agent). The launcher finds Python 3.10+ and runs `bootstrap.py`, which sets umask 077, finds the package (in the checkout, the bundle's `lib/`, or the marketplace the agent installed from) and calls `runtime.hook.main`. Any failure prints `{}`.
2. **Identify.** `hosts.detect` picks the adapter. The adapter normalises the payload: session id, working directory, tool name, arguments, result text and exit status.
3. **Configure.** `LiveContext.build` resolves the configuration once (below) and opens this repository's state.
4. **Control.** `LiveController.handle` dispatches on the event:
   - `SessionStart`: one context block, holding the policy at this session's level and the learned facts. A notice reports any ignored configuration, once.
   - `SubagentStart`: the policy again, for the subagent.
   - `UserPromptSubmit`: `/parsimony:mode` commands switch the level for the session (`default` also saves it); otherwise the loop guard starts a turn.
   - `PostToolUse` / `PostToolUseFailure`: the loop guard records the call and the full output, and may redirect.
   - `Stop` / `SessionEnd`: close the turn; fold the finished session into facts, tool usage and the ledger (in a detached process).
5. **Compress** (`hook._compress`, Claude Code only, `compression=automatic`). After the controller has answered, so the loop guard saw the original: a successful, finished, text Bash result passes through `posthoc.compress_finished`. It applies the eligibility policy (no chains, no `sudo`, no interactive programs, no `PARSIMONY_RAW=1`), the size cap, the engine, diagnostic history, then the minimum saving. The answer is a `PostToolUse` `updatedToolOutput` of the same shape, merged with the controller's answer.
6. **Answer.** One JSON object on stdout. Anything the mechanisms print goes to stderr, so it cannot corrupt the answer.

## Configuration

`runtime/config.py` is the only resolver. Lowest precedence first:

1. Built-in defaults (`LiveConfig`): `policy=full`, `compression=automatic`, `microskills=envfacts` (`learning=local`), `toolprune=propose`, `loopguard=nudge`, `loopguard_judge=off`, `diagnostics=off` (24 h, 100 runs when on).
2. The user file, `~/.parsimony/config.json`.
3. The repository's `.parsimony.json`, restricted to `REPO_FILE_KEYS`: safe values only, never above the user's own value, and no compression tuning.
4. Repository settings written by `parsimony config set`, under `~/.parsimony/repos/<repo>/config.json`.
5. Environment: `PARSIMONY_<SETTING>`, `PARSIMONY_COMPRESSION_<NAME>`, `PARSIMONY_DISABLE`.

Every value is validated, and an invalid value keeps the default and is reported. `sources` records where each value came from (`parsimony config show`). The compression engine receives its settings from this resolver (`compression_overrides`), so it never reads a configuration of its own.

## State

Everything lives under `~/.parsimony` (`PARSIMONY_HOME` overrides), mode 0700:

```
config.json                 user settings
repos/<repo>/config.json    repository settings
repos/<repo>/<agent>/       facts, events.jsonl, ledger.jsonl, sessions, tool usage, deny-list record
hosts/<agent>/catalog.json  the tools a fresh session loads (tools refresh-catalog)
compression/                savings.db, audit.log, delta/ (diagnostic history, when on)
bin/parsimony               launcher for slash commands on agents that substitute no plugin path
errors.log                  tracebacks from hooks that failed open
```

A repository is identified by its git remote, or by its path when it has none, so a clone in two places shares what is learned.

`PARSIMONY_REPO` can supply the remote identity of an exported directory or a
checkout without an origin; it never overrides an existing origin. Learned
facts can be retired with `learn forget` and restored with `learn unforget`.
The saved mechanism state gains an optional `forgotten` dictionary; older
state without it remains readable. Fact writes use an atomic replacement.
Forgetting holds the existing mechanisms lock and refreshes cached injection
text. It preserves the saved record for restoration rather than deleting it.

## Hosts

Each agent differs in events, payload shapes, what a hook answer can do, and how commands are exposed. `runtime/hosts.py` holds one adapter per agent; the matrix of what works where is in [HOST-COMPATIBILITY.md](HOST-COMPATIBILITY.md). Packaging for all of them comes from `scripts/generate_plugin.py`: change the specification there, regenerate, and `--check` in the tests catches drift.

## Model calls

Off by default. When on, `runtime/sidecall.py` runs the agent's own CLI non-interactively with every tool disabled and the hooks themselves switched off (`PARSIMONY_SIDECALL=1`), and charges the call to the session's ledger. An agent whose CLI cannot run a tool-less prompt gets no model calls at all (`NO_SIDE_CALLS`).
