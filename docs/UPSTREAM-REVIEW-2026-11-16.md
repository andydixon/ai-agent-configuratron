# Upstream maintenance review, 16 November 2026

This review carried out `UPDATE_PROMPT.md` after the local Skillmaster
integration. Runtime upstreams were fetched into temporary clones, compared
through Git history and source/test diffs, and selected fixes were adapted to
Parsimony. No upstream installer, hook dispatcher or unreviewed test suite
was executed. The adapted regression tests run against Parsimony's interfaces.

## Baseline

- Work began on `master` at `26fc813` with a clean working tree. All changes
  described here and in the Skillmaster report belong to this task.
- The system Python was 3.9.6, below the existing 3.10 minimum, with no pytest.
  Validation used an isolated temporary Python 3.12.16 environment, pytest
  9.2.0 and Node 24.22.1. No original baseline test pass is claimed before that
  environment was available.
- Before runtime upstream changes: **2,400 passed, 28 skipped**. Reaching this
  baseline required correcting a pre-existing test fixture that matched the
  checkout's `parsimony` name instead of the test bucket, and isolating two
  missing-package tests from an editable pip installation. These changes
  correct test setup without changing product defaults.
- The Skillmaster integration was preserved as local commits `8810bbb`
  (source snapshots and attribution) and `38e2c2e` (catalog, bridge, packaging
  and integration tests).

## Revisions examined

| Source | Integrated baseline | Latest main inspected | Result |
|---|---|---|---|
| TokenEconomizer | `264e7a7f32f0112a06aa83a97b9c2c4681563968` | `583fff78bf504b59d542f953c31e87d01d02ab42` | 123 newer commits; selected patches adapted |
| Ponytail | `96608e078b2d5ea607c5c3b8b5a54d1c1fba6846` | Same | No upstream changes |
| Token-Saver | `bc058577e6e0c6581525f63e3bde963db4229130` | Same | No upstream changes |

TokenEconomizer's inspected head was committed on 15 November 2026 at
21:32:02 UTC−08:00. Its integrated baseline marker remains unchanged because
the update is selective. `upstream.lock.json` records `inspected_commit`,
the 45 source patch references and their scopes, plus deferred features.
An adapted patch reference identifies the source of the relevant change;
it does not claim that every hunk or feature of that commit was imported.

## Assessment and implementation

| Priority | Problem | Adaptation and evidence |
|---|---|---|
| Critical | A repository merge key such as `.` or a path could address the state root or another directory | CLI rejects empty, dot, parent and separator-containing keys before a merge; regression checks leave state intact |
| Important | Pruning could delete an old lock file while the session held its lock | Refresh the held lock before pruning; a competing lock attempt remains excluded |
| Important | JSON values that were valid but not objects could break learning, ledger summaries, Cursor readers and CLI output parsing | Validate record, tool-block and proposer field types; preserve valid entries beside malformed ones |
| Important | Codex packages protected after a proposal formed could still be removed | Recheck protection when displaying and applying proposals, restore only Parsimony-owned entries in eligible local files, and count the capabilities the session actually lacked |
| Important | Codex linked-worktree trust and digit-leading SSH repository owners were identified incorrectly | Respect explicit worktree trust before clone trust, normalise SSH remotes consistently, and retain existing state adoption |
| Important | Heredoc contents, wrapper flags and interpreter flags could disguise edits or make data look like test execution | Recognise actual command boundaries, git options, inline sed/perl scripts, multi-file patches, Python options and Ruby test summaries; preserve failure visibility |
| Important | Synthetic Claude notices and task notifications inflated request or user-prompt counts | Exclude synthetic requests and background notifications from the corresponding counters while retaining actual turns |
| Useful | Cache writes of different lifetimes were priced as though all used the short lifetime | Preserve Claude and Pi's one-hour cache share through readers, ledger and effective-token accounting; apply verified Claude cache-hit ratios |
| Useful | Stale learned facts had no supported retirement action | Add `learn forget ID ...` / `unforget`, preserve old aliases, refresh cached context under the mechanisms lock, and use atomic fact-state writes |
| Useful | Repeated output could be lost when an extractor revisited a saved digest | Recompute over all saved output rather than pairing only one output line per command |
| Useful | Exported source directories could not explicitly share the original repository's identity | Accept `PARSIMONY_REPO` only when the checkout supplies no origin remote |
| Useful | An old system Python or an unusable shim could shadow a supported interpreter | POSIX launchers probe supported versions, preserve an explicit interpreter choice, and retain fail-open hook behaviour |
| Useful | Pi split quoted fact IDs and Windows paths on whitespace | Let the CLI parse the typed argument line; restrict expansion to global options so `run`, compression and Skillmaster child arguments are not rewritten |
| Useful | Antigravity Desktop's edit/write tool names were absent from the existing reader | Add `write_file` and `edit_file` mappings, with a transcript-reader regression |

Cache weights were independently checked against
[Anthropic's pricing documentation](https://platform.claude.com/docs/en/about-claude/pricing).
The change distinguishes cache lifetimes and model-specific cache-hit weights;
it does not turn effective-token estimates into invoice reconciliation.

The relevant code lives in `parsimony/runtime/`, `microskills/`, `loopguard/`,
`trace/`, `pricing.py`, the POSIX launchers and Pi adapter. Shared command
descriptions are regenerated from `scripts/generate_plugin.py`.

## Deferred and excluded changes

- **Factory Droid:** new host, history reader, packaging and model-call
  controls need a separate host integration and live verification.
- **Native Windows Copilot and Antigravity launchers:** require changes to
  Parsimony's generated packaging and validation on native Windows. Existing
  support claims are preserved rather than inferred from upstream results.
- **Apple Foundation Models and per-host paid model/effort controls:** these
  add configuration and execution routes; neither is needed for this
  reliability update. Existing opt-in model-call behaviour is preserved.
- **New non-Claude model price-table rows:** not adopted without an
  independent vendor check. Unknown model accounting continues to report
  that the model is unpriced rather than assume a weight.
- **Upstream installers, auto-updaters and competing hooks:** excluded from
  the runtime. Frozen Skillmaster tools remain separately accessible through
  the explicit optional bridge and retain their documented upstream behaviour.
- **Upstream-only documentation and Windows CI optimisations:** do not change
  Parsimony's implementation and were not copied.

## Validation and limits

- Final suite: **2,636 passed, 28 skipped** on macOS/Python 3.12.16.
- Generated packaging check passes. The complete wheel builds, and its
  imported Skillmaster resources are checked against all 4,875 snapshot
  hashes. A separately installed wheel can search and read workflows.
- Standalone plugin bundle coverage runs without the source checkout beside
  it. Tests cover hook shapes, CLI behaviour, state compatibility, locking,
  permissions, compression and the optional execution bridge.
- `doctor` passes with a temporary writable state root. The normal user
  state root was initially unavailable in the restricted workspace; that
  environment limitation was not treated as a product defect.
- ECC's help and catalog profiles commands run through the bridge on Node.
  No dependency installation or activation of imported hooks was required
  for those two checks. Other optional ECC facilities retain their own
  dependencies and have not all been executed.
- No new live agent sessions were started. Native Windows and optional
  external services were not tested. Claude Code's validator was unavailable.

The 22-fixture compression corpus reproduces the existing percentages.
The deterministic five-arm comparison also reproduces the existing table:
Parsimony injects 817 estimated policy tokens, produces 14,416 estimated
command-output tokens, and replaces 19 of 22 outputs. Skill-discovery
metadata and loaded Skillmaster instructions are outside that measurement.
No improvement in real session cost, task success or hook latency is claimed.

## Security, state and provenance

Defaults remain `policy=full`, automatic local compression, local learning,
tool pruning proposals, a non-blocking loop nudge, and diagnostics off.
No automatic permission approval, telemetry, updater, new dependency or
additional model-call route was introduced. The loop guard still sees the
original tool result before compression.

Fact state has a backwards-compatible optional `forgotten` dictionary. Its
records remain available for `unforget`; retirement is not secure deletion.
Code and tests retain Apache attribution. No licence or dependency change
was found between the three runtime baselines and inspected revisions.
Skillmaster's missing top-level licence texts and Andy's missing licence
declaration remain documented in its separate integration report.

The per-file runtime provenance map is regenerated against the inspected
snapshots. Skillmaster's source files remain byte-preserved and are accounted
for in `snapshot.json`, not relabelled as Parsimony-authored code.
