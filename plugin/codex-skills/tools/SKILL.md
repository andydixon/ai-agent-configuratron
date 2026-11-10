---
name: "tools"
description: >
  Review the tools Parsimony proposes to leave out of this repository's sessions, apply the proposal, or give tools back. Use when the user asks Parsimony to tools, or for `$parsimony:tools`.
---

# Parsimony: tools

Run this command in the repository's root directory:

```
"${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony" --host codex --cwd "$(pwd)" tools ARGS
```

ARGS are what the user asked for, from: `[show | apply [TOOL ...] | restore [TOOL ...] | refresh-catalog | measure]`. With none, leave ARGS out.

Show the output verbatim in a code block. Add nothing unless it contains a warning; then explain the warning in one sentence.

It applies or restores only when I typed `apply` or `restore`; never add them yourself. A change takes effect from the next session.

A command that changes something writes Parsimony's own state under `~/.parsimony`, outside the workspace, which the sandbox keeps read-only: run it with `sandbox_permissions` set to `"require_escalated"` and a one-line `justification`, so that Codex asks the user to approve it. Showing needs no approval.

The command makes no model call. If the launcher does not exist yet, the plugin has not run in a session: ask the user to start a new Codex session in this repository first.
