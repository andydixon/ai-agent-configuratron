---
description: Show or set the Parsimony coding policy level (lite, full, ultra, off)
argument-hint: "[lite | full | ultra | off | default LEVEL]"
---
The arguments I typed after the command are: "$ARGUMENTS".
Run this exact command with the Bash tool, then show me its output verbatim in a code block. Add nothing unless the output contains a warning; then explain the warning in one sentence.

```
cli="${CLAUDE_PLUGIN_ROOT}/scripts/parsimony"; [ -x "$cli" ] || cli="${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony"; "$cli" --cwd "$(pwd)" mode $ARGUMENTS
```

A level by itself applies to this session only; `default LEVEL` also saves it for new sessions. Then follow the policy at the new level.
