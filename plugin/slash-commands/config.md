---
description: Show or change Parsimony's settings: the policy level, compression, learning, tool pruning, the loop guard
argument-hint: "[show | set KEY=VALUE ... [--global] | unset KEY ... [--global]]"
---
The arguments I typed after the command are: "$ARGUMENTS".
Run this exact command with the Bash tool, then show me its output verbatim in a code block. Add nothing unless the output contains a warning; then explain the warning in one sentence.

```
cli="${CLAUDE_PLUGIN_ROOT}/scripts/parsimony"; [ -x "$cli" ] || cli="${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony"; "$cli" --cwd "$(pwd)" config $ARGUMENTS
```

It changes a setting only when I typed `set` or `unset`; never add them yourself. If a setting was rejected, say why in one sentence.
