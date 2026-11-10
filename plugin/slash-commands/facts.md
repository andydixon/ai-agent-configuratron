---
description: Earlier name of /parsimony:microskills - show the repository facts Parsimony injects
---
Run this exact command with the Bash tool, then show me its output verbatim in a code block, with no commentary:

```
te="${CLAUDE_PLUGIN_ROOT}/scripts/parsimony"; [ -x "$te" ] || te="${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony"; "$te" --cwd "$(pwd)" microskills
```
