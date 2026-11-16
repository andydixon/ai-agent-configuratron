---
description: Show, forget or restore the repository facts Parsimony learned
argument-hint: "[show | forget ID ... | unforget ID ...]"
---
The arguments I typed after the command are: "$ARGUMENTS".
Run this exact command with the Bash tool, then show me its output verbatim in a code block. Add nothing unless the output contains a warning; then explain the warning in one sentence.

```
cli="${CLAUDE_PLUGIN_ROOT}/scripts/parsimony"; [ -x "$cli" ] || cli="${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony"; "$cli" --cwd "$(pwd)" learn $ARGUMENTS
```

Only forget or unforget facts when the user asked for that action. With no arguments, show the learned facts.
