---
name: debt
description: >
  List every Parsimony `shortcut:` comment (and legacy `ponytail:` ones) as a
  debt ledger. One-shot report, changes nothing. Use for "list the shortcuts",
  "what did we defer", "shortcut debt", /parsimony:debt.
---
<!-- Adapted from Ponytail (MIT, Dietrich Gebert), skills/ponytail-debt/SKILL.md at commit 96608e0. Modified for Parsimony: renamed, British English. -->

Under the Parsimony coding policy, every deliberate shortcut is marked with a
comment in the form `shortcut: <the limit>, <when to upgrade>`, naming its
ceiling and upgrade path. Older code may use the legacy `ponytail:` marker.
This skill collects them into one ledger so a deferral cannot quietly become
permanent.

## Scan

Grep the repo for comment markers, skipping `.git` and everything the
`.gitignore` files ignore (dependencies, build output, caches, in any stack):

`git grep --no-index --exclude-standard -nE '(#|//|/[*]) ?(shortcut|ponytail):'`  (add other comment prefixes if your stack uses them)

If the user names their own marker word (`/parsimony:debt TODO`), grep for that word instead.

Each hit is one ledger row. The comment prefix keeps prose that merely mentions
the convention out of the ledger. Skip hits that are not a deferral, like a note
about a keyboard shortcut.

## Output

One row per marker, grouped by file:

`<file>:<line>, <what was simplified>. ceiling: <the limit named>. upgrade: <the trigger to revisit>.`

The convention is `shortcut: <the limit>, <when to upgrade>`, so take the
ceiling and the trigger straight from the comment. For an owner per row, add
`git blame -L<line>,<line>`.

Flag the rot risk: any marker comment that names no upgrade path or trigger
gets a `no-trigger` tag. Those are the ones that silently rot.

End with `<N> markers, <M> with no trigger.` Nothing found: `No shortcut debt. Clean ledger.`

## Boundaries

Reads and reports only, changes nothing. To keep the ledger, the user can ask
and it is written to a file (for example `PARSIMONY-DEBT.md`). One-shot.
