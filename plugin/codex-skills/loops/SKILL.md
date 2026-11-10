---
name: "loops"
description: >
  Show what the failure-loop guard saw and did in this repository. Use when the user asks Parsimony to loops, or for `$parsimony:loops`.
---

# Parsimony: loops

Run this command in the repository's root directory:

```
"${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony" --host codex --cwd "$(pwd)" loops
```

Show the output verbatim in a code block. Add nothing unless it contains a warning; then explain the warning in one sentence.

The command makes no model call. If the launcher does not exist yet, the plugin has not run in a session: ask the user to start a new Codex session in this repository first.
