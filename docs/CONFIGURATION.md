# Configuration guide

Parsimony has one resolver for its optimisation runtime. Skillmaster's catalog
has no separate activation configuration; optional upstream tools retain the
settings their own implementations read.

Use `parsimony config` to see effective settings and their sources. The
[generated reference](CONFIGURATION-REFERENCE.md) lists every resolver field,
choice, numeric bound, compression setting, threshold and key alias.

## Precedence and storage

From lowest to highest precedence:

1. Built-in defaults.
2. User configuration: `${PARSIMONY_HOME:-$HOME/.parsimony}/config.json`.
3. The target checkout's `.parsimony.json`, restricted as described below.
4. Trusted repository settings written by `parsimony config set`, in the
   repository's state directory under the state root.
5. Recognised `PARSIMONY_*` environment overrides.

```sh
parsimony config set policy=lite
parsimony config set policy=full --global
parsimony config unset policy
PARSIMONY_POLICY=ultra parsimony config
```

The first command saves a repository-specific preference. The second saves a
user-wide default. The third removes the repository preference so a lower
source can apply. The last supplies a process-local override. Changing a
trusted setting through the CLI does not edit the checkout's `.parsimony.json`.

Most changes apply from the next hook call. Learned content and pruning state
may need another fold or session; the CLI reports relevant timing. Existing
model context is not retroactively removed when a setting changes.

### Repository files have restricted authority

A `.parsimony.json` can arrive with code you clone. It may reduce the policy,
compression, learning or loop-guard behaviour, select `off`/`propose` pruning,
reduce fact limits and add protections. It cannot increase those behaviours
above the user's setting, enable assisted learning or the judge, enable
retention or automatic pruning, or tune compression. Rejected values are
reported rather than silently becoming trusted.

For example, this is a conservative project file:

```json
{
  "policy": "lite",
  "learning": "off",
  "toolprune_protect": ["collaboration"]
}
```

It can still be reduced further by the user's settings. A key appearing in
the generated reference's repository-file column means the resolver can
consider it; the value must also pass these restrictions.

## Main controls

| Setting | Default | Purpose |
|---|---|---|
| `policy` | `full` | Coding instructions: `off`, `lite`, `full`, `ultra` |
| `compression` | `automatic` | `off`, `manual` wrapper use, or eligible automatic hook compression |
| `learning` | `local` | Friendly setting for `off`, deterministic `local`, or model-assisted `assisted` learning |
| `toolprune` | `propose` | `off`, proposals only, or deliberately enabled `auto` application |
| `loopguard` | `nudge` | `off` or a redirect and later notice; legacy `stop` is treated as `nudge` |
| `loopguard_judge` | `off` | Permit the optional model judge when `on` |
| `diagnostics` | `off` | Retain redacted diagnostic snapshots when `on` |

`learning=local` maps to `microskills=envfacts`; `assisted` maps to
`envfacts+distiller`. The canonical `distiller` value selects only that layer.
The default local layer makes no model calls. `paid_model` chooses a model
for enabled side calls, with host-specific fallback behaviour; it does not
enable a call by itself. Per-host model/effort settings and local Foundation
Models routing from newer upstream work were deferred and are not settings
in this resolver.

`policy` is distinct from the resolver's `mode` (`auto`, `interactive`,
`headless`), which describes execution context. The `parsimony mode` command
is the user-facing coding-policy command; use `config` for the context setting.

## Learning and pruning controls

| Setting | Purpose |
|---|---|
| `microskills_max_facts`, `microskills_max_tokens` | Bound the injected fact block |
| `microskills_propose_every` | Cadence of model proposals when assisted learning is enabled |
| `vocabulary` | Choose automatic, generic, Python/git or Node/web observations |
| `toolprune_evidence` | Prompt evidence needed before proposing unused tools |
| `toolprune_min_sessions` | Minimum number of sessions contributing evidence |
| `toolprune_sessions` | Session window used for pruning evidence |
| `toolprune_quiet_minutes` | Idle period before an automatically pending application |
| `toolprune_protect` | Additional tool/capability protections, with supported name patterns |
| `shadow` | Collect proposals/observations without ordinary application behaviour; inspect the relevant command before using it as a diagnostic mode |

Retire individual facts with `learn forget`; configuration is not a substitute
for that operation. Pruning protections are checked when a list is used, so
a stale proposal does not override a newly added protection.

## Guard thresholds and optional facilities

`loopguard_aggr` selects `conservative`, `default` or `aggressive` thresholds.
Individual `loopguard.NAME` overrides use the finite numeric ranges in the
reference. A guard “turn” in those thresholds counts tool calls within a
prompt-turn, not user messages. `loopguard_nudges` controls the configured
nudge allowance; no setting authorises permission approval or forcefully
terminating the agent.

`repomap`, `repomap_tokens`, `repomap_python` and `repomap_timeout` configure
the optional aider-backed repository map. `history_import`, `history_days`,
`history_max_sessions` and `history_dirs` control eligible earlier session
imports. History import is off by default and uses its local import path.

`pi_cli`, `pi_extensions` and `hermes_cli` select executables or extensions
needed by their existing integrations. A custom extension is code you choose
to load; a cloned repository cannot enable these keys through its own file.

## Compression and retention

Use `compression.NAME=VALUE` for exposed engine tuning:

```sh
parsimony config set compression.max_output_bytes=10000000
parsimony config set diagnostics=on diagnostics_retention_hours=24 diagnostics_max_runs=100
```

The generated table lists every exposed key. Useful groups are:

- Output eligibility and bounds: `min_input_length`,
  `min_compression_ratio`, `max_output_bytes`, `wrap_timeout`, `max_chain_depth`.
- Text preservation: diff/context limits, file head/tail limits, search caps,
  traceback limits and `generic_*` controls.
- Diagnostic preservation: `recover_critical_lines` and
  `generic_keep_critical`. Setting either to zero can remove its safety net;
  those values are not recommended merely to increase savings.
- Processor-specific presentation: lint examples, Cargo warning groups,
  Docker/Kubernetes log bounds, database rows and jq thresholds.
- Statistics: `chars_per_token` is an estimate, and `db_prune_days` controls
  the engine's statistics retention.
- Exceptions: `disabled_processors` and `redaction_allowlist` can change
  compression or masking behaviour and belong in trusted settings.

`compression.enabled`, `compression.delta_enabled` and related `delta_*`
settings are owned by the top-level compression/diagnostics controls and are
not exposed as independent dotted settings. `user_processors_dir` and the
engine's `debug` field are also not offered through this configuration API.

Diagnostic defaults are 24 hours and 100 runs when enabled, capped at
168 hours and 1,000 runs. `diagnostics=off` stops that enabled behaviour;
use `diagnostics clear` to remove retained snapshots. Retired learned facts,
the compression audit log and upstream tools' own storage have different
lifecycles. See [Security](../SECURITY.md).

## Environment variables outside the settings table

| Variable | Meaning |
|---|---|
| `PARSIMONY_HOME` | State root; defaults to `~/.parsimony` |
| `PARSIMONY_REPO` | Explicit remote identity for an export or checkout lacking an origin; an existing origin wins |
| `PARSIMONY_HOST` | Host selection input where supported by host detection |
| `PARSIMONY_PYTHON` | Interpreter explicitly selected for the plugin launchers |
| `PARSIMONY_DISABLE=1` | Disables the optimisation runtime through the resolver; it is not a general block on explicit CLI commands or upstream tools |
| `PARSIMONY_RAW=1` | Raw-output escape for the compression command path |

The generated reference lists resolver environment mappings, including
`PARSIMONY_COMPRESSION_<NAME>` and JSON threshold overrides. An arbitrary
`PARSIMONY_` name is not automatically a supported setting. Host-specific
variables and variables read by optional imported tools are governed by their
implementations, not this resolver.

Runtime-owned launcher, side-call and session markers should normally be left
to the plugin. The root variables printed or set by the Skillmaster bridge
identify source resources; they do not migrate upstream settings into Parsimony.
