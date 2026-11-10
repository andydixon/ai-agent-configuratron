---
description: Show what Parsimony has learned for this repository and what it has done
---
Run this exact command with the Bash tool, then show me its output verbatim in a code block. Add nothing unless the output contains a warning, in which case explain the warning in one sentence.

```
te="${CLAUDE_PLUGIN_ROOT}/scripts/parsimony"; [ -x "$te" ] || te="${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony"; "$te" --cwd "$(pwd)" status
```
