---
name: skillmaster
description: Find and use the bundled Skillmaster workflows from Andy's skill pack, Matt Pocock's engineering skills, and ECC. Use for Skillmaster requests or their securityaudit, aitm, summarise, debullshit, stern-mode, spec, ticket, TDD, domain modelling, handoff, specialist review, memory, evaluation, and orchestration workflows.
---

# Skillmaster

Use the bundled catalog to load the workflow needed for the user's task.
Run `parsimony skillmaster search WORDS --kind skill` (or `--kind command`,
`agent`, `rule`, `context`, `workflow`, `script`, `hooks`). If `parsimony` is
not on PATH, use `${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony`, or the
plugin's `scripts/parsimony` launcher. In a source checkout,
`python3 -m parsimony` also works from the checkout root.

1. Search for the task, or use an exact name such as `securityaudit` or `tdd`.
   Sources are `andy`, `matt`, and `ecc`. Catalog IDs retain bucket paths and
   namespaces, so a similarly named workflow cannot replace another one.
2. Run `parsimony skillmaster show ID` to read the selected instructions.
   `parsimony skillmaster path ID` returns the real file path. The complete
   source trees are bundled, including scripts, templates and references.
3. Follow the selected workflow within the user's requested scope. Resolve
   relative resource links from its original file, and source repository paths
   from the source root printed by `show`. References to the target project
   still refer to the user's working repository. When another skill or ECC
   agent is named, find it through the catalog. Describe unavailable host
   tools rather than claiming to have used them. Preserve workflows marked
   `disable-model-invocation: true` for explicit user invocation; catalog JSON
   records this flag and marks Matt's experimental skills.
4. Upstream snippets using `${CLAUDE_PLUGIN_ROOT}`, `${PLUGIN_ROOT}`, or
   an installed ECC path must use the printed ECC source root, rather than
   Parsimony's root. Source instructions do not authorize installations,
   commits, publishing, network calls, or external messages beyond the task.

`parsimony skillmaster ecc -- ARGS` explicitly invokes ECC's original CLI
with Node, the target repository as its working directory, and ECC root
variables pointing at the bundled snapshot. `parsimony skillmaster exec ID --
ARGS` runs a catalogued Python, Node, Bash, or PowerShell script. Inspect the
script and its prerequisites first; these tools retain upstream behavior and
may write state or access the network. Optional dependencies are listed in
the source's package manifests. Parsimony does not install them automatically.

No imported hooks, rules, MCP configurations, or updates run automatically.
Parsimony's existing runtime remains responsible for compression, repository
facts, pruning, and loop protection. Consult `docs/SKILLMASTER-INTEGRATION.md`
in the checkout for source limitations and the integration review.
