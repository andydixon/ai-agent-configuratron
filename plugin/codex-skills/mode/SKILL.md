---
name: "mode"
description: >
  Show or set the Parsimony coding policy level (lite, full, ultra, off). Use when the user asks Parsimony to mode, or for `$parsimony:mode`.
---

# Parsimony: mode

Run this command in the repository's root directory:

```
"${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony" --host codex --cwd "$(pwd)" mode ARGS
```

ARGS are what the user asked for, from: `[lite | full | ultra | off | default LEVEL]`. With none, leave ARGS out.

Show the output verbatim in a code block. Add nothing unless it contains a warning; then explain the warning in one sentence.

A level by itself applies to this session only; `default LEVEL` also saves it for new sessions. Then follow the policy at the new level.

A command that changes something writes Parsimony's own state under `~/.parsimony`, outside the workspace, which the sandbox keeps read-only: run it with `sandbox_permissions` set to `"require_escalated"` and a one-line `justification`, so that Codex asks the user to approve it. Showing needs no approval.

The command makes no model call. If the launcher does not exist yet, the plugin has not run in a session: ask the user to start a new Codex session in this repository first.
