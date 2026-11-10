---
name: "config"
description: >
  Show or change Parsimony's settings: the policy level, compression, learning, tool pruning, the loop guard. Use when the user asks Parsimony to config, or for `$parsimony:config`.
---

# Parsimony: config

Run this command in the repository's root directory:

```
"${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony" --host codex --cwd "$(pwd)" config ARGS
```

ARGS are what the user asked for, from: `[show | set KEY=VALUE ... [--global] | unset KEY ... [--global]]`. With none, leave ARGS out.

Show the output verbatim in a code block. Add nothing unless it contains a warning; then explain the warning in one sentence.

It changes a setting only when I typed `set` or `unset`; never add them yourself. If a setting was rejected, say why in one sentence.

A command that changes something writes Parsimony's own state under `~/.parsimony`, outside the workspace, which the sandbox keeps read-only: run it with `sandbox_permissions` set to `"require_escalated"` and a one-line `justification`, so that Codex asks the user to approve it. Showing needs no approval.

The command makes no model call. If the launcher does not exist yet, the plugin has not run in a session: ask the user to start a new Codex session in this repository first.
