---
name: "benchmark"
description: >
  Measure compression on Parsimony's corpus, or on a command you name. Use when the user asks Parsimony to benchmark, or for `$parsimony:benchmark`.
---

# Parsimony: benchmark

Run this command in the repository's root directory:

```
"${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony" --host codex --cwd "$(pwd)" benchmark ARGS
```

ARGS are what the user asked for, from: `[--corpus | COMMAND]`. With none, leave ARGS out.

Show the output verbatim in a code block. Add nothing unless it contains a warning; then explain the warning in one sentence.

The command makes no model call. If the launcher does not exist yet, the plugin has not run in a session: ask the user to start a new Codex session in this repository first.
