# Parsimony development plan

A short running record of stages and blockers. Detailed design lives in `docs/ARCHITECTURE.md`.

## Decisions

- **Backbone: TokenEconomizer's runtime.** It already has one dispatcher, nine verified host
  adapters, per-repository state, locking, fail-open hooks and a CLI. Rewriting it would throw
  away verified host behaviour. Token-Saver's engine and Ponytail's policy plug into it.
- **Compression never rewrites a command.** Token-Saver's Claude Code hook rewrote Bash commands
  and returned `permissionDecision: "allow"`, which skips the user's permission prompt. Parsimony
  instead compresses a *finished* result in `PostToolUse` through `updatedToolOutput`, which
  Claude Code documents for built-in tools. The command, its exit status, its side effects and
  its permission check are untouched. Failed calls (`PostToolUseFailure`) are never compressed.
- **Codex: no transparent compression.** Codex 0.167.0's hook schema refuses `updatedInput`
  without `permissionDecision: allow` and accepts output replacement only for MCP tools. Codex
  gets `parsimony run -- <command>` and skill guidance instead, and the docs say so.
- **Model calls are opt-in.** Learning is local by default (`envfacts`); the distiller and the
  loop judge, which call a model through the agent's own CLI, are off unless asked for.
- **Tests adapted from upstream keep upstream's defaults** (`tests/conftest.py`), so each still
  checks what it was written for; Parsimony's defaults and integration have their own tests.

## Stages

1. [x] Research and provenance: upstreams cloned and pinned (`upstream.lock.json`).
2. [x] Core import: one package, renamed state root (`~/.parsimony`), unified configuration
   resolver (`parsimony/runtime/config.py`) feeding the compression engine; upstream suites
   green except packaging tests awaiting stage 7.
3. [x] Coding policy (Ponytail) in the dispatcher: modes, session switches, subagents.
4. [x] Compression in `PostToolUse`, `parsimony run`, diagnostics retrieval.
5. [x] Learning and tool pruning defaults verified (`propose`, `envfacts`).
6. [x] Loop guard: judge opt-in, compression never hides an error from it.
7. [x] Host packaging generated from one manifest; Claude Code and Codex first.
8. [x] Unified CLI, stats, doctor, benchmark, installer.
9. [x] Upstream maintenance documents and update prompt.
10. [x] Hardening, threat model, full verification, benchmarks.

## Blockers and open questions

- **Live verification.** Claude Code 2.1.322 was verified live (policy and compression, with a
  real model). Codex 0.167.0 was verified with its end-to-end tests (install, hooks, policy in
  the model request) against a stand-in model; its tool-call path, skills and `SubagentStart`
  were not exercised. No other agent was installed. HOST-COMPATIBILITY.md has each agent's
  evidence level.
- **Antigravity compression deferred.** Token-Saver's `AfterTool` deny-with-reason approach tells
  the model a successful command was denied; revisit if agy documents a real output replacement.
- **Policy effect not benchmarked.** Whether the policy yields smaller, still-correct changes
  needs agent runs on a task suite (docs/BENCHMARKS.md, "Not measured").
