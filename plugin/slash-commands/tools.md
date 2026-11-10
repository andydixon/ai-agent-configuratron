---
description: Review the tools Parsimony proposes to leave out of this repository's sessions, apply the proposal, or give tools back
argument-hint: "[show | apply [TOOL ...] | restore [TOOL ...] | refresh-catalog | measure]"
---
The arguments I typed after the command are: "$ARGUMENTS".
Run this exact command with the Bash tool, then show me its output verbatim in a code block. Add nothing unless the output contains a warning; then explain the warning in one sentence.

```
cli="${CLAUDE_PLUGIN_ROOT}/scripts/parsimony"; [ -x "$cli" ] || cli="${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony"; "$cli" --cwd "$(pwd)" tools $ARGUMENTS
```

It applies or restores only when I typed `apply` or `restore`; never add them yourself. A change takes effect from the next session.
