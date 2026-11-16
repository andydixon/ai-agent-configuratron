# Skillmaster integration review

For operating instructions, read the [Skillmaster guide](SKILLMASTER.md).
The [complete catalog](SKILLMASTER-CATALOG.md) links all components to their
source, and the [maintenance guide](SKILLMASTER-MAINTENANCE.md) documents
schemas, update limitations and distribution checks. This document records
the integration review and its evidence.

The import reviewed the structure, manifests, skill entry points, execution
entry points, hooks, dependency declarations and packaging of all three local
collections. A byte inventory covers every retained file. This is an
integration review and static inventory, not a line-by-line security audit of
every upstream implementation or proof that every upstream workflow runs.

## Inventory

| Collection | Snapshot | Canonical skills | Integration |
|---|---|---:|---|
| Andy's Skill Pack | `codex-skills-main`, no supplied version | 5 | `securityaudit`, `aitm`, `debullshit`, `summarise`, `stern-mode` |
| ECC | `ECC-main`, package version 2.2.3 | 314 | Domain skills, 71 specialist agent definitions, 98 commands, optional tool CLI and scripts |
| Matt Pocock | `skills-main`, package version 1.3.2 | 38 | Engineering and productivity workflows, misc and experimental workflows |

The catalog also contains 122 rules, 3 contexts, 1 workflow document,
5 hook configuration files and 370 scripts. Translations, host-specific
copies, examples, tests, dependency lockfiles, native code and other resources
remain in the source trees. They are not all independent catalog components.
In total, 4,875 files are retained, about 63 MB before compression. The
source paths, exact byte counts, executable bits and SHA-256 hashes are in
[`snapshot.json`](../parsimony/skillmaster/snapshot.json).

The import excludes `.DS_Store`, Git internals, installed dependencies,
Python bytecode and cache directories. One internal file symlink is
materialised, with its original link recorded. No external symlink is followed.
Namespaced IDs preserve collisions: ECC's `code-review` command and Matt's
`code-review` skill remain distinct. Ambiguous bare names produce an error.

## Decisions and overlaps

| Area | Decision and reason |
|---|---|
| Skill discovery | One shared router and a searchable JSON catalog; load the selected workflow and its supporting files on demand |
| Runtime compression, learned facts, pruning, loop guard | Keep Parsimony's existing coordinated runtime; ECC's overlapping implementations remain explicit optional tools |
| ECC `PreToolUse`, gating and hook dispatchers | Retain as source resources without registering them; blocking and duplicate hooks conflict with Parsimony's lifecycle |
| Host rules, permission configuration and MCP servers | Preserve for inspection; no automatic writes to host configuration |
| Memory, instincts, evaluations, dashboards and orchestration | Preserve original tools and resources; access the ECC CLI through `parsimony skillmaster ecc -- ARGS` or individual scripts through `exec` |
| Python LLM abstraction and Rust/ECC2/Pi implementations | Preserve source; their own runtimes, builds and dependencies are required when used |
| Updaters, installers and external service integrations | Preserve original behaviour behind explicit execution; no background activation or automatic dependency installation |
| Existing policy and skill names | Preserve Parsimony's master policy and skills; imported workflows retain source IDs |

Skill instructions are agent workflows, not programs executed by `show`.
The selected instructions can be followed within the target host's available
capabilities. Specialist agent definitions are discoverable resources; they
are not registered as native host agents by this integration. Explicit-only
and experimental skill metadata are preserved in the catalog.

The execution bridge uses argument arrays without a shell wrapper, preserves
exit status and the target repository's working directory, and points ECC's
plugin root variables at its own snapshot. It does not sandbox the upstream
program. Upstream scripts may call models, access networks, install software,
write outside the workspace, or require credentials. The host's ordinary
execution permissions still apply. Such activity is outside Parsimony's
optimisation accounting and default no-network runtime guarantee.

## Findings in the supplied sources

- None of the roots includes a top-level licence file. ECC and Matt declare
  MIT in their package manifests; Andy's collection has no supplied licence
  declaration. Existing nested licences are preserved. Licence provenance
  must be completed before redistribution.
- Matt's plugin manifest references `skills/engineering/ask-matt`, which is
  absent. The import does not invent that workflow; the shared router
  searches the workflows actually present.
- Andy's README lists four default skills, while the supplied tree also has
  `stern-mode`. All five are catalogued.
- ECC's skill counts differ between its README-like documents and plugin
  interface text. The catalog counts the 314 canonical `skills/**/SKILL.md`
  files actually supplied, rather than translations or stale claims.
- ECC's Node tools declare runtime packages including TOML, YAML, schema and
  SQLite libraries. Its Python LLM component requires Python 3.11 and provider
  SDKs. These are optional, not added to Parsimony's standard library runtime.
- Upstream path snippets may assume a separately installed ECC plugin.
  `show` prints the real source root; the router explains path translation.
  This does not certify all host-specific snippets as portable.

## Maintenance and delivery

`python3 scripts/import_skillmaster.py ../Skillmaster` reconstructs the
snapshots and catalog from the supplied directories. It refuses to replace
changed snapshot files, so a later update requires an explicit reviewed sync.
`parsimony skillmaster verify` checks imported bytes against the inventory.
The snapshots have no supplied Git commit IDs; their content inventory is
tracked separately from the optimisation runtime's `upstream.lock.json`.

`scripts/generate_plugin.py` copies the shared router into Codex's generated
skills and exposes shared skills to Pi. `scripts/build_plugin.py` already
bundles the Python package and therefore includes the snapshots. `setup.py`
includes hidden resources in Python distributions and the source trees are
excluded from package discovery, avoiding accidental installation as modules.

Automated coverage exercises catalog discovery, collisions, source integrity,
path traversal rejection, script argument/environment handling, missing
optional runtimes and a plugin bundle running without the checkout beside it.
See the final validation record for executed results; no new live host
compatibility is implied by the imported source trees.

Validation completed on 16 November 2026: the integration baseline passed
2,400 tests with 28 skipped; the subsequent runtime maintenance pass passed
2,636 tests with 28 skipped. All 4,875 source hashes match both the local
snapshots and packaged wheel. The separate wheel installation and plugin
bundle can read the catalog without the source checkout. ECC help and
catalog profiles were exercised on Node 24.22.1. No additional live host or
external service compatibility is claimed. The runtime maintenance results
are in [UPSTREAM-REVIEW-2026-11-16.md](UPSTREAM-REVIEW-2026-11-16.md).
