---
name: "doctor"
description: >
  Check Parsimony's installation, hooks and state, and say what to fix. Use when the user asks Parsimony to doctor, or for `$parsimony:doctor`.
---

# Parsimony: doctor

Run this command in the repository's root directory:

```
"${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony" --host codex --cwd "$(pwd)" doctor
```

Show the output verbatim in a code block. Add nothing unless it contains a warning; then explain the warning in one sentence.

The command makes no model call. If the launcher does not exist yet, the plugin has not run in a session: ask the user to start a new Codex session in this repository first.
