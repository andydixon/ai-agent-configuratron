---
name: "repos"
description: >
  List the repositories Parsimony keeps state for, or merge one into another. Use when the user asks Parsimony to repos, or for `$parsimony:repos`.
---

# Parsimony: repos

Run this command in the repository's root directory:

```
"${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony" --host codex --cwd "$(pwd)" repos ARGS
```

ARGS are what the user asked for, from: `[list | merge FROM INTO]`. With none, leave ARGS out.

Show the output verbatim in a code block. Add nothing unless it contains a warning; then explain the warning in one sentence.

A command that changes something writes Parsimony's own state under `~/.parsimony`, outside the workspace, which the sandbox keeps read-only: run it with `sandbox_permissions` set to `"require_escalated"` and a one-line `justification`, so that Codex asks the user to approve it. Showing needs no approval.

The command makes no model call. If the launcher does not exist yet, the plugin has not run in a session: ask the user to start a new Codex session in this repository first.
