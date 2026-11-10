---
name: "stats"
description: >
  Show what Parsimony saved: compressed output, injected facts, pruned tools. Use when the user asks Parsimony to stats, or for `$parsimony:stats`.
---

# Parsimony: stats

Run this command in the repository's root directory:

```
"${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony" --host codex --cwd "$(pwd)" stats ARGS
```

ARGS are what the user asked for, from: `[--json]`. With none, leave ARGS out.

Show the output verbatim in a code block. Add nothing unless it contains a warning; then explain the warning in one sentence.

The command makes no model call. If the launcher does not exist yet, the plugin has not run in a session: ask the user to start a new Codex session in this repository first.
