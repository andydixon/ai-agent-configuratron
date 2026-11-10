---
description: Check Parsimony's installation, hooks and state, and say what to fix
---
Run this exact command with the Bash tool, then show me its output verbatim in a code block. Add nothing unless the output contains a warning; then explain the warning in one sentence.

```
cli="${CLAUDE_PLUGIN_ROOT}/scripts/parsimony"; [ -x "$cli" ] || cli="${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony"; "$cli" --cwd "$(pwd)" doctor
```
