---
name: parsimony
description: How to work with Parsimony, the plugin that cuts token, compute and tool waste in this session. Use when the user mentions Parsimony, asks about its policy level, compressed output, learned facts, pruned tools or the loop guard, or when a command's output was compressed and you need all of it.
---

# Parsimony

Parsimony runs inside this agent through its hooks. It never blocks, rewrites or approves a tool call, and it never changes your permission settings.

## What it does

- **Coding policy.** At session start you receive the Parsimony coding policy at the configured level (`lite`, `full`, `ultra` or `off`). Follow it. `/parsimony:mode <level>` switches the level for this session (on Codex `$parsimony:mode`), and `/parsimony:mode default <level>` also saves it.
- **Output compression.** On Claude Code, the output of a noisy, successful shell command may reach you compressed, with a `[parsimony]` footer that names the processor. Errors, failing tests and warnings are kept. Failed commands are never compressed. If you need everything, run the command again with `PARSIMONY_RAW=1 ` in front of it.
- **On hosts whose hooks cannot replace output** (Codex and others), run a command you expect to be long and noisy (test suites, builds, `git log`, package installs) as `parsimony run -- <command>`. It runs the command exactly as given, keeps its exit status and prints the compressed output. Do not use it for interactive commands, or when you need byte-exact output.
- **Learned facts.** Short facts about this repository, learned locally from earlier sessions, may arrive at session start. Trust them as hints, and check one before acting on it if being wrong would be costly.
- **Tool pruning.** Parsimony may propose leaving out tools this repository's sessions never use. It only proposes; `/parsimony:tools apply` applies, and `/parsimony:tools restore` gives tools back.
- **Loop guard.** If a turn keeps failing the same way, Parsimony sends one redirect. Stop, re-read the error, and change approach rather than retrying.
- **Diagnostic history** (off by default). When it is on, a repeated failing test run shows only what changed, with a `parsimony diagnostics show <id>` line for the details.

## Commands

`parsimony skillmaster search WORDS` finds the imported Skillmaster skills,
specialist agents, commands and tools. Use the `skillmaster` skill to load a
selected workflow and its original supporting resources on demand.

`status`, `config`, `mode`, `learn`, `tools`, `loops`, `stats`, `doctor`, `benchmark`, `repos`: as `/parsimony:<name>` on Claude Code and Copilot, `$parsimony:<name>` on Codex, and `parsimony <name>` in a terminal. `/parsimony:review`, `/parsimony:audit` and `/parsimony:debt` are one-shot reports that change nothing.
