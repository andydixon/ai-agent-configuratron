# Benchmarks

What was measured, how to reproduce it, and what has not been measured. All numbers below were produced on 2026-11-10 from this repository's code; none are copied from upstream.

## 1. Compression corpus

Token-Saver's 22 audit fixtures (`parsimony/compression/audit.py`): synthetic but realistic output from git, pytest, jest, cargo, npm, pip, docker, linters, type checkers and file listings. Reproduce with:

```sh
parsimony benchmark            # full report, with the compressed text for each scenario
parsimony benchmark --json     # {scenario: % of tokens saved}
```

| Scenario | Saved |
|---|---:|
| npm install (220 packages) | 99.9% |
| curl download (100 progress lines) | 100.0% |
| cargo build (120 crates) | 97.8% |
| pytest (200 passed, 30 warnings, 0 failures) | 97.7% |
| git diff --stat (25 files) | 96.0% |
| pytest (500 passed, 2 failed) | 95.4% |
| pip install -r requirements.txt (30 packages) | 95.1% |
| jest (50 suites, all passing) | 94.4% |
| tree (350+ lines) | 92.6% |
| eslint (55 violations, 2 rules) | 88.8% |
| docker build (20 steps) | 87.7% |
| ruff check (110 violations, 4 rules) | 87.4% |
| find . -name '*.py' (205 results) | 83.2% |
| git log --oneline (50 entries) | 79.4% |
| git diff (5 files, 20 context lines each) | 75.9% |
| npm audit (15 vulnerabilities) | 72.9% |
| ls (126 items) | 57.0% |
| mypy (30 errors, 5 rules) | 54.8% |
| git status (30+ files, verbose) | 32.7% |
| git status -s (45 files) | 0.0% |
| cat large_file.py (1000 lines) | 0.0% |
| tsc (7 type errors) | 0.0% |

In "pytest (500 passed, 2 failed)" both failures, their assertions and their locations are kept; the 500 passes become one line. The engine leaves source code (`cat`) and short error lists (`tsc`) alone.

## 2. Comparison of the five arms

```sh
python scripts/compare.py --upstream <folder holding the upstream clones>
```

Two deterministic numbers per arm, in tokens (characters / 4): the context it adds at session start on a repository with nothing learned yet, and what the model receives for the 22 corpus commands, each run once and succeeding.

| Arm | Session context | Command output | Total |
|---|---:|---:|---:|
| Baseline (no plugin) | 0 | 43,679 | 43,679 |
| Ponytail | 714 | 43,679 | 44,393 |
| Token-Saver | 0 | 13,690 | 13,690 |
| TokenEconomizer | 0 | 43,679 | 43,679 |
| Parsimony | 817 | 14,416 | 15,233 |

How to read it:

- Parsimony's command output is 5% above Token-Saver's for two deliberate reasons. Each replaced output carries a one-line footer saying it was compressed and how to get all of it. And Parsimony leaves output alone when the saving is under 10% or 200 characters; it replaced 19 of the 22. Token-Saver got its number by rewriting commands and approving them, which bypassed the user's permission prompt; Parsimony does not do that.
- Parsimony's policy is 103 tokens longer than Ponytail's, because of the additions in UPSTREAM-MAP (understanding the flow, reporting what was verified, more never-cut items).
- TokenEconomizer and Parsimony add learned facts once a repository has history. This measures a fresh repository, so that context is 0.
- These arms are measured with each upstream's own defaults, except that Token-Saver's session message (a savings summary shown to the user, not the model) and its network update check are not counted.

## 3. Live check

One headless Claude Code 2.1.322 session (Haiku), described in [HOST-COMPATIBILITY.md](HOST-COMPATIBILITY.md). A real `git diff --stat` of 6,837 characters reached the model as 66 characters plus the footer, with the policy in context.

## Maintenance recheck

Rechecked on 2026-11-16 after the Skillmaster integration and selected runtime
upstream fixes. All 22 compression fixture percentages above are unchanged.
`scripts/compare.py` reproduced every value in the five-arm table, including
Parsimony's 817 tokens of policy context and 14,416 tokens of command output
(19 of 22 replacements). These figures do not measure the on-demand
Skillmaster workflow content or host skill-discovery metadata.

## Not measured

- **Whether the coding policy makes changes smaller and still correct.** That needs agent runs on a task suite, with each arm and a correctness check. Ponytail publishes its own results; Parsimony has not reproduced them, and they are not quoted here.
- **End-to-end session cost** with learned facts, tool pruning and the loop guard. TokenEconomizer's experiments measured those for its own mechanisms; the harness (`experiments/` upstream) was not imported, and Parsimony's changed defaults (`propose` instead of `auto`, the judge off) change the results.
- **Real-world compression** across your own commands: `parsimony stats` reports what was actually saved on your machine.
- **Hook latency.** Not benchmarked; every hook runs within its per-event timeout, and compression is skipped above `compression.max_output_bytes`.
