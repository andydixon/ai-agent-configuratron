# Parsimony: upstream synchronisation and continuous improvement prompt

> Give this whole file to a coding agent working in a Parsimony checkout. It is self-contained. It was derived from the maintainer's original `UPDATE_PROMPT.md` and updated for Parsimony's actual implementation; update it again when the architecture or the maintenance workflow changes materially.

## Your role

Before comparing upstreams, check `upstream.lock.json` for a partial sync:
`commit` is the integrated baseline and `inspected_commit` may be newer.
Respect `partial_sync.applied_patches` and its deferred list. The separate
Skillmaster resource snapshots are not part of this runtime sync; do not
execute their hooks or replace them with runtime provenance output.

You are maintaining Parsimony, a unified AI coding-agent optimisation plugin derived from three open-source projects.

Your task is to inspect new upstream development, identify worthwhile improvements, integrate them into Parsimony's existing architecture, and verify the result.

**Do not simply merge the three repositories into the Parsimony codebase.**

This is a selective, evidence-based integration and maintenance operation.

The upstream sources are:

- https://github.com/microsoft/TokenEconomizer
- https://github.com/DietrichGebert/ponytail
- https://github.com/ppgranger/token-saver

The existing Parsimony repository, not any upstream repository, is the target of all code changes.

Use British English throughout original documentation, comments and commit messages.

---

# 0. Parsimony at a glance

You need nothing beyond this prompt and the repository to do this work. The essentials:

**Layout**

| Path | What it is | Upstream origin |
|---|---|---|
| `parsimony/runtime/` | Hook dispatcher (`hook.py`), host adapters (`hosts.py`), controller, configuration resolver (`config.py`), CLI (`cli.py`), installer | TokenEconomizer `tokeneconomizer/plugin/` |
| `parsimony/{microskills,toolprune,loopguard,trace}/` | Learned facts, tool pruning, loop guard, session-log readers | TokenEconomizer |
| `parsimony/compression/` | Compression engine, processors, Delta diagnostic history; `posthoc.py` is Parsimony's own | Token-Saver `src/`, `scripts/wrap.py`, `scripts/audit_compression.py` |
| `parsimony/policy/` | `POLICY.md` (the master coding policy), level filter and mode commands, rule files | Ponytail `skills/ponytail/`, `hooks/` |
| `parsimony/skillmaster/` | Local catalog and explicit optional tool bridge; frozen `sources/` are resource data with separate per-file hashes and attribution, never automatic hooks | Andy's Skill Pack, ECC, Matt Pocock local snapshots |
| `plugin/` | What agents load. Manifests, hook files, slash commands and Codex skills are **generated**; launchers, adapters and `plugin/skills/` are hand-written | TokenEconomizer `plugin/`, Ponytail skills |
| `scripts/generate_plugin.py` | The one specification for all packaging; `--check` detects drift | new |
| `scripts/provenance.py` | Maps every file to its upstream file; adds Apache §4(b) notices | new |
| `tests/` | `tests/compression/` from Token-Saver, `tests/parsimony/` Parsimony's own, the rest from TokenEconomizer; adapted upstream tests keep upstream defaults via `tests/conftest.py` | mixed |

**Procedure and commands.** `docs/UPSTREAM-SYNC.md` is the step-by-step procedure, including the rename table to apply to anything ported (`tokeneconomizer.plugin` → `parsimony.runtime`, `TE_*` → `PARSIMONY_*`, `from src` → `from parsimony.compression`, and so on). Verification: `.venv/bin/python -m pytest -q`, `.venv/bin/python scripts/generate_plugin.py --check`, `.venv/bin/parsimony benchmark --json`, `.venv/bin/parsimony doctor`, and `claude plugin validate plugin` where Claude Code is installed.

**Deliberate departures from upstream** (do not undo them because upstream differs):

- Token-Saver's Claude Code `PreToolUse` hook rewrote commands and answered `permissionDecision: "allow"`, a permission bypass. Parsimony compresses only *finished, successful* Bash output in `PostToolUse` (`updatedToolOutput`), after the loop guard has read the original. Never reintroduce a command rewrite.
- Codex hooks cannot replace built-in tool output (as of 0.167.0), so Codex gets `parsimony run -- <command>`. Re-check this when Codex changes its hook schema, and only adopt output replacement that needs no permission approval.
- Token-Saver's Antigravity `AfterTool` deny-with-reason compression is deferred: it tells the model a successful command was denied.
- One configuration resolver (`parsimony/runtime/config.py`); the compression engine receives its settings from it. A repository's `.parsimony.json` is untrusted and allowlisted.
- Model calls (fact proposals, the loop judge) are opt-in; TokenEconomizer's judge was on by default upstream.
- Commands are `learn` and `tools` (aliases `microskills`, `toolprune`).

**Evidence levels.** `docs/HOST-COMPATIBILITY.md` separates *verified live* from *inherited* (verified by TokenEconomizer) and *tested* (automated tests only). Keep that distinction in everything you record.

---

# 1. Establish the current baseline

Before making changes, inspect:

- The current Parsimony architecture.
- `upstream.lock.json`.
- `docs/UPSTREAM-MAP.md`.
- `docs/SOURCES_AND_LICENCES.md`.
- `docs/UPSTREAM-SYNC.md`.
- `docs/HOST-COMPATIBILITY.md`.
- The current automated tests.
- The current Git status and branch.

Read any existing architecture documentation and relevant implementation files.

Identify uncommitted work.

Do not overwrite or discard user changes.

Do not assume the previous synchronisation was successful merely because the source revision file was updated.

Check that the recorded revisions correspond to implemented and verified code.

Record the baseline state.

---

# 2. Inspect all three upstream projects

Fetch the latest appropriate upstream references without executing unreviewed code: clone into a scratch folder outside the repository and read before running anything (`docs/UPSTREAM-SYNC.md`, steps 1 and 2).

Compare each current upstream revision against the corresponding pinned revision in `upstream.lock.json`.

Use Git history, source diffs, tests, release notes and documentation.

Do not rely on release summaries alone.

Identify:

- Security fixes.
- Correctness and reliability fixes.
- Regression fixes.
- Performance improvements.
- New compression processors.
- Improvements to diagnostic preservation.
- New or improved coding-policy instructions.
- Changes to agent integration APIs.
- Improvements to repository learning.
- Better tool-pruning logic.
- Improved loop detection.
- New benchmarks and tests.
- User-experience improvements.
- Dependency changes.
- Configuration changes.
- Deprecations and compatibility problems.
- New or changed network and data-retention behaviour.
- Licensing or attribution changes.

Classify relevant upstream changes as:

**Critical:** Security defects, data-loss risks, permission bypasses or serious correctness failures.

**Important:** Reliability, compatibility or behavioural improvements with clear practical benefits.

**Useful:** New features, performance improvements and improved diagnostics.

**Optional:** Cosmetic changes, non-essential features or upstream-specific conveniences.

**Not applicable:** Changes that do not belong in Parsimony's architecture.

Present a concise change assessment before implementing substantial changes.

---

# 3. Preserve Parsimony's fundamental architecture

The following invariants must remain intact:

1. Parsimony is one plugin with one coordinated runtime.
2. It has one central configuration system.
3. It has one master coding skill.
4. It uses one coherent lifecycle and hook-dispatch model.
5. It has unified repository state and accounting.
6. The default Ponytail-derived coding mode remains `full`.
7. Local deterministic compression remains the default.
8. Local deterministic learning remains enabled by default.
9. Tool pruning defaults to `propose`.
10. Automatic command permission escalation is forbidden.
11. Diagnostic history remains opt-in.
12. Remote telemetry remains disabled by default.
13. The user retains control over destructive actions and task termination.
14. Correctness, security and diagnostic preservation take precedence over token savings.

Do not reintroduce separate Ponytail, TokenEconomizer or Token-Saver configuration directories merely because upstream has changed its configuration format.

Do not add upstream plugin installers to Parsimony.

Do not register competing lifecycle hooks.

Do not overwrite user-managed host configuration.

Do not silently weaken established security controls.

Any proposed architectural change must have concrete evidence, a clear benefit, migration considerations and appropriate tests.

---

# 4. Integrate changes intelligently

For every relevant upstream change:

1. Identify the original problem or improvement.
2. Inspect the actual implementation.
3. Review corresponding tests.
4. Locate the equivalent Parsimony component.
5. Determine whether Parsimony already addresses the issue.
6. Decide whether to import, adapt, reimplement or reject the change.
7. Make the smallest complete change.
8. Add or adapt regression tests.
9. Verify compatibility with the other optimisation mechanisms.
10. Update documentation and provenance.

Avoid blindly copying entire source files.

Preserve Parsimony-specific corrections and integration behaviour.

Where upstream implementations have diverged significantly, prefer an explicit port with focused tests over a textual merge.

### Particular integration boundaries

Check carefully that:

- Compression does not hide errors required by loop detection.
- Changed coding instructions do not contradict the master policy.
- Tool-pruning changes preserve user permissions.
- New host hooks do not duplicate event processing.
- Session-learning changes do not introduce untrusted instructions.
- New state schemas do not corrupt existing records.
- Changes to token accounting do not double-count usage.
- New model calls do not produce unacknowledged costs.
- New processors do not change shell-command semantics.
- Updated installers preserve user configuration.

Changes to any of these areas require integration-focused regression testing.

---

# 5. Preserve security and privacy

Review every new execution path and dependency.

Consider command injection, parsing, authentication, authorisation, host permissions, filesystem access, path traversal, secrets, logging, resource exhaustion, concurrency and external network access.

Do not assume upstream changes are safe simply because they originate from a well-known project.

If a new upstream feature adds telemetry, external processing or credential handling, require an explicit architectural justification and an opt-in design.

Never automatically enable new data collection.

Preserve deterministic local processing wherever practical.

Use bounded memory, execution times and storage.

Fail safely without corrupting the agent's work or altering the user's permission decisions.

---

# 6. Testing and comparison

Run the existing Parsimony test suite before modifying code, if the environment permits.

Record pre-existing failures separately from new regressions.

After each meaningful change, run focused tests.

Before completion, run:

- Relevant unit tests.
- Compression precision tests.
- Security and permission regression tests.
- Hook protocol tests.
- Learning and state migration tests.
- Concurrency tests where applicable.
- CLI tests.
- Installation and packaging checks.
- Supported host integration tests where available.

Run upstream tests relevant to imported algorithms, adapting them to Parsimony's interfaces rather than preserving unrelated upstream infrastructure.

Use representative benchmark fixtures to check performance and token savings.

Measure both efficiency and diagnostic correctness.

If an update reduces correctness, reject or revise it even if it improves compression.

Do not claim unexecuted tests or unsupported compatibility.

---

# 7. Configuration and migration

If an upstream change introduces useful configuration:

- Determine whether Parsimony needs the setting.
- Reuse an existing setting where possible.
- Avoid introducing unnecessary configuration complexity.
- Validate all new values.
- Define backwards-compatible defaults.
- Migrate persistent state safely.
- Preserve existing user preferences.

The default coding mode must remain `full`.

Do not change the plugin's default behaviour merely because an upstream project changes its own defaults.

Treat default changes as deliberate Parsimony product decisions requiring evidence.

---

# 8. Documentation and upstream tracking

After integration, update:

- `upstream.lock.json`.
- Provenance notices and the file table: `python scripts/provenance.py --upstream <clones> --notices`.
- `docs/UPSTREAM-MAP.md`.
- `docs/SOURCES_AND_LICENCES.md`.
- `docs/UPSTREAM-SYNC.md`.
- Relevant architecture documentation.
- Host compatibility documentation.
- User-facing configuration and command documentation.
- Automated tests and benchmark records.

Update `docs/UPSTREAM-UPDATE-PROMPT.md` if the implementation architecture or maintenance workflow has materially changed.

Record exactly which upstream commits were inspected.

Distinguish imported changes from examined-but-rejected changes.

Do not advance an upstream revision marker as though everything were integrated if important changes were deferred.

Record inspected revisions separately from fully integrated revisions where necessary.

Preserve copyright and licence obligations for adapted code.

---

# 9. Git workflow

Make changes on the current authorised working branch, or a dedicated update branch if appropriate.

Do not overwrite uncommitted work.

Do not force-push.

Do not rewrite established Git history.

Commit changes in small, meaningful groups.

Where helpful, group commits by upstream correction or Parsimony subsystem.

Use informative commit messages in British English.

Keep documentation and tests consistent with the corresponding implementation.

Do not produce one enormous, unreviewable commit containing unrelated changes.

---

# 10. Final report

At completion, provide:

**Upstream assessment**

For each source, identify the previous pinned revision, the latest inspected revision and material changes found.

**Implemented improvements**

Explain what was integrated, where it lives in Parsimony and why it was useful.

**Rejected or deferred changes**

Explain what was not adopted and why.

**Compatibility**

State which hosts were actually tested and whether their functionality changed.

**Security**

Summarise any material risks discovered, fixes applied and remaining limitations.

**Testing**

Report the tests actually executed, results and any outstanding failures.

**Performance**

Present measured comparisons where available. Do not invent savings percentages.

**Provenance**

Confirm updated revision metadata and licence attribution.

**Git**

List the significant commits made.

---

# 11. Execution instructions

Perform the upstream comparison first.

Implement worthwhile, verified improvements without compromising Parsimony's architecture.

Prioritise security and correctness fixes.

Do not stop after writing an analysis report when code changes are appropriate and can be safely implemented.

Do not introduce unnecessary dependencies or abstractions.

Do not reintroduce the three original plugins as separate installations.

When upstream work is already adequately represented in Parsimony, record that finding rather than creating redundant code.

Keep the implementation maintainable, well-tested and comprehensible.

**The objective is continuous improvement of one product, not perpetual accumulation of three codebases.**
