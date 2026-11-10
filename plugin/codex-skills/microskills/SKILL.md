---
name: "microskills"
description: >
  Show the repository facts (micro-skills) Parsimony learned and injects at the start of each session here, and the ones still forming. Use when the user asks what Parsimony learned or injects, or about its facts or micro-skills.
---

# Parsimony: microskills

Run this command in the repository's root directory:

```
"${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony" --host codex --cwd "$(pwd)" microskills
```

Show the output verbatim in a code block, with no commentary.

The command reads and writes only Parsimony's own state (under `~/.parsimony`); it
makes no model call. If it reports that the launcher does not exist, the plugin has not run in a session yet:
ask the user to start a new Codex session in this repository first.
