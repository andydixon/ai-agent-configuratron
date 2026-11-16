# Upstream synchronisation

How to bring improvements from TokenEconomizer, Token-Saver and Ponytail into Parsimony. Parsimony is one product, not a mirror of three. Each upstream change is assessed, then imported, adapted, reimplemented or rejected, with tests. To have an agent do the work, give it [UPSTREAM-UPDATE-PROMPT.md](UPSTREAM-UPDATE-PROMPT.md).

## Before you start

The latest completed review is [UPSTREAM-REVIEW-2026-11-16.md](UPSTREAM-REVIEW-2026-11-16.md).
For a partial sync, `commit` remains the integrated baseline;
`inspected_commit` and `partial_sync.applied_patches` record the newer source
and selected adaptations. Check these before porting the same fix again.
The source trees used for provenance comparison should be checked out at
`inspected_commit` when present, otherwise `commit`.

Skillmaster's local source collections are independently inventoried in
`parsimony/skillmaster/snapshot.json`. This runtime update procedure does not
refresh, execute or relabel those snapshots. Review them separately with
`scripts/import_skillmaster.py` and preserve their attribution and resources.

```sh
git status                                   # no uncommitted work you would lose
.venv/bin/python -m pytest -q                # record the baseline: failures before you change anything
.venv/bin/python scripts/generate_plugin.py --check
```

Read `upstream.lock.json`, [UPSTREAM-MAP.md](UPSTREAM-MAP.md) and [ARCHITECTURE.md](ARCHITECTURE.md).

## 1. Fetch, without running anything

Clone each upstream into a scratch folder outside this repository. Do not install it or run its scripts or tests yet: read first.

```sh
mkdir -p ../upstream && cd ../upstream
git clone https://github.com/microsoft/TokenEconomizer.git
git clone https://github.com/ppgranger/token-saver.git
git clone https://github.com/DietrichGebert/ponytail.git
```

## 2. Compare against the pinned revisions

For each upstream, with `OLD` the commit in `upstream.lock.json`:

```sh
git -C TokenEconomizer log --oneline OLD..origin/main
git -C TokenEconomizer diff --stat OLD..origin/main
git -C TokenEconomizer diff OLD..origin/main -- tokeneconomizer/ plugin/ tests/
```

Where to look in each:

| Upstream | Paths that matter | Lands in |
|---|---|---|
| TokenEconomizer | `tokeneconomizer/plugin/`, `tokeneconomizer/{microskills,toolprune,loopguard,trace}/`, `plugin/`, `tests/` | `parsimony/runtime/`, the mechanisms, `plugin/` (via the generator), `tests/` |
| Token-Saver | `src/`, `src/processors/`, `scripts/wrap.py`, `scripts/audit_compression.py`, `tests/` | `parsimony/compression/`, `tests/compression/` |
| Ponytail | `skills/ponytail/SKILL.md`, `skills/ponytail-{review,audit,debt}/`, `hooks/ponytail-config.js`, `hooks/ponytail-instructions.js` | `parsimony/policy/POLICY.md`, `plugin/skills/`, `parsimony/policy/__init__.py` |

Watch for changes to:

- **host hook contracts** (new events, answer fields, permission semantics);
- **network access, telemetry and retention**: anything new is opt-in in Parsimony, or rejected;
- **anything that executes commands**: Token-Saver's command rewrite hook stays out, whatever changes upstream;
- **licences**: `LICENSE`, any new `NOTICE` file, new third-party code or dependencies.

## 3. Classify

| Class | Meaning | Action |
|---|---|---|
| Critical | Security defect, data loss, permission bypass, serious correctness failure | Integrate first, with a regression test |
| Important | Reliability, compatibility or behaviour with clear practical benefit | Integrate |
| Useful | New processors, performance, better diagnostics | Integrate if it fits |
| Optional | Cosmetic, upstream-specific conveniences | Usually skip |
| Not applicable | Does not fit Parsimony's architecture (installers, updaters, separate configuration) | Record and skip |

## 4. Integrate

For each change worth taking: read the implementation and its tests; find the Parsimony equivalent through UPSTREAM-MAP; check whether Parsimony already covers it; then make the smallest complete change. Prefer porting a change with its tests to copying whole files over Parsimony's adaptations. Renames to apply to anything copied:

| Upstream | Parsimony |
|---|---|
| `tokeneconomizer.plugin` | `parsimony.runtime` |
| `tokeneconomizer` | `parsimony` |
| `TE_*`, `TOKENECONOMIZER_HOME` | `PARSIMONY_*`, `PARSIMONY_HOME` |
| `~/.tokeneconomizer`, `te`, `te-hook`, `te_bootstrap.py` | `~/.parsimony`, `parsimony`, `parsimony-hook`, `bootstrap.py` |
| `from src` / `import src` | `from parsimony.compression` / `import parsimony.compression as src` |
| `TOKEN_SAVER_DEBUG`, `TOKEN_SAVER_SESSION`, `TOKEN_SAVER_DB_DIR` | `PARSIMONY_DEBUG`, `PARSIMONY_SESSION`, `PARSIMONY_COMPRESSION_DB_DIR` |
| `token-saver delta show` | `parsimony diagnostics show` |
| `microskills` / `toolprune` commands | `learn` / `tools` |

Settings: never add an upstream configuration file or environment prefix. Add any new setting to `parsimony/runtime/config.py` (validated, with its default, and with a decision on whether `.parsimony.json` may set it). For the compression engine, add it to Token-Saver's `_DEFAULTS` in `compression/config.py`, and it becomes `compression.<name>` automatically.

Packaging: never edit generated files. Change `scripts/generate_plugin.py` and run it.

Keep these defaults unless there is evidence and a deliberate decision: `policy=full`, `compression=automatic`, `learning=local`, `toolprune=propose`, `loopguard=nudge`, `loopguard_judge=off`, `diagnostics=off`, no telemetry, no automatic updates.

## 5. Verify

```sh
.venv/bin/python -m pytest -q
.venv/bin/python scripts/generate_plugin.py --check
.venv/bin/parsimony benchmark --json          # compare with docs/BENCHMARKS.md
.venv/bin/parsimony doctor
claude plugin validate plugin && claude plugin validate .     # where Claude Code is installed
```

Integration boundaries that need their own tests when touched: compression must not hide an error from the loop guard; policy text must not contradict `POLICY.md`; tool pruning must not touch the user's own permission entries; a new hook event must not be processed twice; state schema changes must read old records; model calls must stay opt-in and be charged to the ledger; processors must not change what a command does.

## 6. Record

1. `upstream.lock.json`: the new `commit`, `commit_date`, `version`, `git_describe` and `inspected` date. If important changes were deferred, set `inspected` to the newest commit examined and leave `commit` at what is actually integrated, with a `note`.
2. `python scripts/provenance.py --upstream ../upstream --notices`, then regenerate the file table in UPSTREAM-MAP.md (see [SOURCES_AND_LICENCES.md](SOURCES_AND_LICENCES.md)).
3. UPSTREAM-MAP.md: the mechanism tables, including what was rejected or deferred and why.
4. HOST-COMPATIBILITY.md if host behaviour changed, with the evidence level.
5. BENCHMARKS.md if compression results changed.
6. Regenerate documentation with `python scripts/document_reference.py`; check
   it with `--check` after parser, resolver or catalog changes. Update human
   command/configuration guides when semantics change.
7. Commit in small groups, one per upstream change or subsystem, with British English messages. Never force-push or rewrite history.
