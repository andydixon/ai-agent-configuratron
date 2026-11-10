---
name: "learn"
description: >
  Show the repository facts Parsimony learned and injects at session start. Use when the user asks Parsimony to learn, or for `$parsimony:learn`.
---

# Parsimony: learn

Run this command in the repository's root directory:

```
"${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony" --host codex --cwd "$(pwd)" learn
```

Show the output verbatim in a code block. Add nothing unless it contains a warning; then explain the warning in one sentence.

The command makes no model call. If the launcher does not exist yet, the plugin has not run in a session: ask the user to start a new Codex session in this repository first.
