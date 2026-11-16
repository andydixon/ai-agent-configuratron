# Troubleshooting

Start with the command's exact error and the project/host it targeted. The
[command guide](COMMANDS.md), [configuration guide](CONFIGURATION.md) and
[Skillmaster guide](SKILLMASTER.md) explain normal behaviour.

## Python or the launcher is unavailable

Parsimony requires Python 3.10 or newer. Check `python3 --version`; some macOS
systems provide Python 3.9 as `python3`. A supported version can run the CLI
directly, or be selected for the plugin through `PARSIMONY_PYTHON`.

```sh
PARSIMONY_PYTHON=/absolute/path/to/python3.12 plugin/scripts/parsimony doctor
```

The POSIX launcher otherwise searches supported versioned names and skips
unusable shims. An explicitly selected old interpreter is honoured and then
reported as too old. Hook launch failures can return `{}` by design, so an
agent continuing normally does not prove its optimisation hooks ran.

If `parsimony` is not on PATH, run `python3 -m parsimony` from the checkout
root. The session launcher under `~/.parsimony/bin/` is created by plugin
activity, not guaranteed merely by cloning the repository.

## The core package is missing from an installed plugin

Use the existing standalone bundle builder or the documented local
marketplace installation. A copy of `plugin/` alone may not contain the Python
core. The bundle includes it under `lib/parsimony/`; installations from a
checkout also rely on the documented symlink or marketplace-source lookup.

`Parsimony: its core package was not found` is a packaging/location problem.
Retain the checkout where a clone-backed installation expects it, or rebuild
and reinstall the complete bundle. Do not copy only a generated skill folder
and assume its source resources moved with it.

## The Skillmaster skill does not appear

Confirm the installed plugin includes its generated Codex skill copy or the
shared skills directory appropriate to the host. Regenerate packaging after
changing the shared skill, and refresh/restart the host as required by its
installation procedure. Check the actual installed copy rather than only the
checkout. Host support and live verification differ; see the
[compatibility matrix](HOST-COMPATIBILITY.md).

The terminal catalog remains available independently of automatic skill
discovery. Imported upstream skill names are not all registered as separate
host skills; use `skillmaster search` and the shared router.

## No results, unknown component or ambiguous name

- An empty search returns success with zero matches. Search uses all supplied
  words as case-insensitive substrings of ID/description; use fewer words.
- `unknown component` means the exact ID or bare name was not found. Copy an
  ID from the catalog. `show` names are case-sensitive, even though search is not.
- `ambiguous component` lists matching IDs. Choose a full ID such as
  `matt:skill:engineering/code-review`; filters from an earlier search do not
  persist into `show`.
- Not every retained source file has its own catalog entry. Browse from a
  component's printed source root to inspect supporting resources.

## A resource is missing or changed

Run `parsimony skillmaster verify`. Compare the reported file with the trusted
Git version and `snapshot.json`. Preserve intentional local edits before
repairing anything. Rebuild an incomplete bundle or wheel from a verified tree.

`missing bundled resource` can indicate a partial copy, packaging omission,
renamed resource or inconsistent catalog. `component path leaves the source
snapshots` is a containment refusal; do not weaken that check to repair a
bad path. Fix the resource/catalog relationship instead.

The importer refuses a differing existing destination with `snapshot differs`.
It refuses both local edits and newer source versions. There is no force flag.
Follow the [reviewed update procedure](SKILLMASTER-MAINTENANCE.md) rather than
editing hashes or deleting the whole source tree.

## An optional tool will not run

`node is required`, `bash is required` or `pwsh is required` means that
interpreter was not found on PATH. Python scripts use the interpreter running
Parsimony. A missing package/SDK, authentication error or child traceback is
usually an upstream-tool prerequisite; inspect its original source manifest
and instructions. Do not assume a missing module means the main runtime
requires that dependency.

`exec accepts scripts only` means an instruction document was supplied to
`exec`; use `show` and follow the workflow through an agent. Scripts can still
depend on a particular host, platform or working directory. The bridge keeps
the target repository as the working directory and sets source-root variables;
it does not translate every upstream snippet or build native projects.

## Configuration, state or fact changes are refused

Inspect `parsimony config`, including its warnings and sources. Environment
overrides can mask a setting you saved. A repository's `.parsimony.json`
cannot enable model calls, retention or automatic removals; trusted user
configuration is separate. Unknown dotted compression settings may be owned
by the top-level diagnostic controls instead.

State-changing commands need write access to `PARSIMONY_HOME`. In a restricted
agent, use the host's normal permission process or a terminal with access to
your state. Do not move a real user's state merely to suppress an error. A
temporary `PARSIMONY_HOME` is useful for an isolated diagnostic, but it starts
with different facts and settings and does not repair the original state.

`learn forget` needs an existing fact ID for the selected repository and host.
Use `learn` with the same `--cwd` and `--host`. A busy lock is a reason to retry
after the current fold finishes. `unforget` cannot reconstruct a saved fact
record that was manually removed; its message distinguishes that case.

## Compression or host behaviour differs from expectations

Check `config`, `doctor` and [host compatibility](HOST-COMPATIBILITY.md).
Automatic result replacement is host-dependent; on other hosts, explicit
`parsimony run -- COMMAND` is the available path. Raw, failed, unfinished or
unsupported results can deliberately bypass automatic compression. Use
`compression explain 'COMMAND'` or `benchmark --dry-run -- COMMAND` to inspect
routing without executing the command.

Preserve the original command, exit status and output when reporting a
compression issue. A missing informational line can be investigated with the
raw escape; a failed run should not be hidden by automatic compression.
`errors.log` under the state root records hook failures, but may contain
sensitive paths or tracebacks. Review and redact excerpts before sharing them.

## Documentation or generated files are stale

```sh
python3 scripts/document_reference.py --check
python3 scripts/generate_plugin.py --check
```

Regenerate the affected output from its source, review the diff and commit
the source/output changes together. Generated reference tables are not the
place to change runtime defaults or imported workflow instructions.
