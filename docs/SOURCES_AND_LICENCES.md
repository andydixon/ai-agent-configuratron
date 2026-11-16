# Sources and licences

Parsimony's optimisation runtime is a derivative work of three open-source projects. It also includes local Skillmaster source snapshots, described below. This document records what each contributed, under which licence, and how Parsimony meets each licence's conditions. The runtime's per-file detail is in [UPSTREAM-MAP.md](UPSTREAM-MAP.md); its exact revisions are in [`upstream.lock.json`](../upstream.lock.json).

## Local Skillmaster snapshots

`parsimony/skillmaster/sources/` preserves the supplied `../Skillmaster`
collections. ECC's `package.json` declares MIT, version 2.2.3; Matt Pocock's
declares MIT, version 1.3.2. Andy's supplied collection has no licence
declaration. None of the three supplied roots contains a licence text or Git
revision metadata. Nested licence files are retained verbatim. These snapshots
have **incomplete licence provenance**; the combined runtime's existing SPDX
expression does not establish a licence grant for every imported file.
Obtain the missing notices and Andy's licence grant before redistributing
these collections. No licence text or copyright holder has been invented.

The per-file SHA-256 inventory and source findings are in
[`snapshot.json`](../parsimony/skillmaster/snapshot.json). The import process
materialises the internal `skills-main/AGENTS.md` link to its original content
and excludes filesystem metadata, dependency installations and bytecode.
It otherwise retains source content, including existing attribution and
licences. [SKILLMASTER-INTEGRATION.md](SKILLMASTER-INTEGRATION.md) records
the integration boundaries. This is a local snapshot import, not a claim
that these collections were fetched from or compared against GitHub.

## Upstream sources

| Project | Author | Licence | Revision used | Licence text |
|---|---|---|---|---|
| [TokenEconomizer](https://github.com/microsoft/TokenEconomizer) | Microsoft and the TokenEconomizer authors | Apache License 2.0 | `264e7a7f32f0112a06aa83a97b9c2c4681563968` (2026-11-08, version 0.1.0) | [LICENSES/Apache-2.0-TokenEconomizer.txt](../LICENSES/Apache-2.0-TokenEconomizer.txt) |
| [Token-Saver](https://github.com/ppgranger/token-saver) | ppgranger and contributors | Apache License 2.0 | `bc058577e6e0c6581525f63e3bde963db4229130` (2026-11-05, source version 3.0.1) | [LICENSES/Apache-2.0-Token-Saver.txt](../LICENSES/Apache-2.0-Token-Saver.txt) |
| [Ponytail](https://github.com/DietrichGebert/ponytail) | Dietrich Gebert | MIT | `96608e078b2d5ea607c5c3b8b5a54d1c1fba6846` (2026-10-29, version 5.3.3) | [LICENSES/MIT-Ponytail.txt](../LICENSES/MIT-Ponytail.txt) |

Neither Apache-licensed project ships a `NOTICE` file or names a copyright holder in its licence, so there is no upstream notice text to carry forward (Apache-2.0 §4(d)). Parsimony's own [`NOTICE`](../NOTICE) records the attributions anyway.

## Parsimony's licence

The 16 November 2026 runtime review adapted selected TokenEconomizer patches
through `583fff78bf504b59d542f953c31e87d01d02ab42`. The original integrated
baseline stays pinned because additional upstream features were deferred;
`upstream.lock.json` records each selected source patch and the inspected
heads. Ponytail and Token-Saver had no newer main commits. No change to the
three runtime upstreams' licence or dependency declarations was found.
The applied and deferred changes are described in
[UPSTREAM-REVIEW-2026-11-16.md](UPSTREAM-REVIEW-2026-11-16.md).

Code and text written for Parsimony are licensed under the **GNU Affero General Public License v3.0 or later** ([LICENSE](../LICENSE)). The combined work is described by the SPDX expression `AGPL-3.0-or-later AND Apache-2.0 AND MIT`, which is the `license` in `pyproject.toml` and every plugin manifest.

**Compatibility.** Apache-2.0 code may be included in a work distributed under GPLv3-family licences: the Free Software Foundation lists Apache-2.0 as compatible with GPLv3, and the AGPLv3 is GPLv3 with an added network-use clause (§13). MIT is compatible with both. The adapted files keep their original licences, and their obligations are met as below. The network clause matters only to someone who offers a modified Parsimony to users over a network. Parsimony itself runs locally and serves no network users.

## How the conditions are met

**Apache-2.0 §4, for code from TokenEconomizer and Token-Saver:**

- (a) *Give recipients a copy of the licence.* Both texts are in `LICENSES/`, and `scripts/build_plugin.py` copies `LICENSES/` and `LICENSE` into every plugin bundle.
- (b) *Modified files carry prominent notices that they were changed.* Every modified Python, TypeScript and shell file carries a line `Modified for Parsimony: adapted from <project> <path>`, added by `scripts/provenance.py --notices`. Modified files that cannot carry a comment (JSON manifests, Markdown, test fixtures) are covered by this statement: **every file listed as `modified` in [UPSTREAM-MAP.md](UPSTREAM-MAP.md) was changed for Parsimony**, typically by renaming identifiers, paths and environment variables, and in many cases by integrating it with Parsimony's runtime.
- (c) *Retain copyright, patent, trademark and attribution notices.* Token-Saver's per-file Apache headers are kept unchanged at the top of each file, before the modification notice. TokenEconomizer's files carried no headers.
- (d) *Include NOTICE contents.* There are none upstream; see above.
- Trademarks (§6): "TokenEconomizer", "Token-Saver" and "Ponytail" are used only to describe origin. Parsimony is not endorsed by their authors.

**MIT, for text and code from Ponytail:** the copyright notice and permission notice are in `LICENSES/MIT-Ponytail.txt`, shipped in every bundle. Files adapted from Ponytail say so: `parsimony/policy/__init__.py` in its docstring, `parsimony/policy/POLICY.md` here and in UPSTREAM-MAP, and each `plugin/skills/{review,audit,debt}/SKILL.md` in a comment under its front matter.

## What is not included

Nothing else from the upstream repositories ships in Parsimony: not TokenEconomizer's `experiments/`, not Token-Saver's installers, updater or platform hooks, and not Ponytail's JavaScript hooks, benchmark data, images or translations.

Parsimony's optimisation runtime and Skillmaster catalog have no third-party runtime dependencies. Optional imported tools have their own dependencies, documented in the preserved source manifests. Its tests use `pytest` (MIT).

## Keeping this accurate

After every upstream sync (see [UPSTREAM-SYNC.md](UPSTREAM-SYNC.md)):

1. update `upstream.lock.json`;
2. run `python scripts/provenance.py --upstream <clones> --notices`, which adds notices to newly modified files;
3. regenerate the file table in UPSTREAM-MAP.md from the same script;
4. check each upstream `LICENSE` and any new `NOTICE` file for changes, and update `LICENSES/` and this document.
