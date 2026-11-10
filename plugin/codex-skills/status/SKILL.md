---
name: "status"
description: >
  Show what Parsimony has learned for this repository, what it has done, and what its sessions cost. Use when the user asks Parsimony to status, or for `$parsimony:status`.
---

# Parsimony: status

Run this command in the repository's root directory:

```
"${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony" --host codex --cwd "$(pwd)" status
```

Show the output verbatim in a code block. Add nothing unless it contains a warning; then explain the warning in one sentence.

The command makes no model call. If the launcher does not exist yet, the plugin has not run in a session: ask the user to start a new Codex session in this repository first.
