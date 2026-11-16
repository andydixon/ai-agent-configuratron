# Skillmaster user guide

Skillmaster makes the supplied Andy, ECC and Matt Pocock collections accessible
inside Parsimony. It provides searchable instructions and their original
resources, plus an explicit bridge to optional upstream tools.

The optimisation runtime continues to handle policy, compression, learned
facts, pruning and loop protection. Loading the collections does not register
their hooks, MCP servers, rules, installers or native specialist agents.

## Start here

Use Python 3.10 or newer and install Parsimony as described in the
[README](../README.md#install). Search and reading need only the Python standard
library. Node is needed for ECC's optional CLI; individual facilities may need
additional packages, runtimes, credentials or host integrations.

```sh
parsimony skillmaster search security --kind skill
parsimony skillmaster show securityaudit
parsimony skillmaster path securityaudit
```

`show` prints the component ID, source root, actual file path and original
instructions. Read those instructions and the resources relevant to the task.
It does not execute the instructions or perform an audit by itself.

Without the PATH command, run `python3 -m parsimony` from the checkout root.
An active plugin also provides `plugin/scripts/parsimony`, or the session
launcher at `${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony`. The latter
exists after the plugin has created it during a session.

### Inside an agent

On hosts that discover the shared skill, ask for the Skillmaster workflow:

```text
Use Skillmaster's securityaudit workflow to review this repository.
Use Matt's to-spec workflow for this feature.
Find ECC's Python specialist review instructions and review this change.
```

Claude Code exposes `/parsimony:skillmaster`; Codex exposes
`$parsimony:skillmaster`. Codex receives a generated copy of the shared router,
and Pi's manifests include the shared skill directory. Other hosts can use the
terminal catalog even when they do not discover that skill automatically.
See [host compatibility](HOST-COMPATIBILITY.md) for evidence and limits.

Selecting a workflow does not create host capabilities it requires. An agent
definition is a resource the current agent can consult or delegate when its
host supports delegation. It is not automatically installed as a native agent.

## What is included

| Source key | Collection | Canonical skills | Snapshot version |
|---|---|---:|---|
| `andy` | Andy's Skill Pack | 5 | No supplied package version |
| `ecc` | ECC | 314 | 2.2.3 |
| `matt` | Matt Pocock's workflows | 38 | 1.3.2 |

The full [catalog](SKILLMASTER-CATALOG.md) lists 1,027 components: 357 skills,
71 agents, 98 commands, 122 rules, 3 contexts, 1 workflow, 370 scripts and 5
hook configurations. The complete snapshots retain 4,875 files, including
translations, templates, examples, tests, host copies and implementation code.
Retained files are not necessarily distinct catalog components.

Andy's skills cover `securityaudit`, `aitm`, `summarise`, `debullshit` and
`stern-mode`. Matt's collection covers engineering, productivity, miscellaneous
and experimental workflows. ECC supplies language and framework guidance,
specialist reviews, operational workflows and optional automation tools.

## Find a component

```sh
parsimony skillmaster search python --source ecc --kind skill
parsimony skillmaster search code review
parsimony skillmaster list --source andy --kind skill
parsimony skillmaster list --kind agent --json
parsimony skillmaster search memory --json
```

`list` and `search` currently use the same filter implementation. Each accepts
zero or more query words, `--source`, `--kind` and `--json`. All query words must
occur somewhere in the ID and description combined, ignoring case. Matching
uses substrings, not semantic search, ranking, regular expressions or a search
of every source file. Try fewer words when a query returns no result.

Supported kinds:

| Kind | Contents | How to use it |
|---|---|---|
| `skill` | A canonical `SKILL.md` | Read it with `show`, then follow the workflow |
| `agent` | A specialist agent definition | Read role and tool requirements; use available host capabilities |
| `command` | An upstream command document | Read the procedure; its presence does not register a new slash command |
| `rule` | A rule document | Inspect relevant conventions before deciding whether to adopt them |
| `context` | A context preset | Read the selected context when relevant |
| `workflow` | A workflow document | Read the sequence and prerequisites |
| `script` | A catalogued executable source file | Inspect it; optionally invoke through `exec` |
| `hooks` | A hook configuration | Inspect it; the catalog does not activate it |

## IDs, names and ambiguity

IDs have the form `SOURCE:KIND:KEY`:

```text
andy:skill:securityaudit
matt:skill:engineering/tdd
ecc:skill:python-patterns
ecc:script:catalog
```

The key retains bucket or script subdirectory names where needed. Exact IDs
and bare names are case-sensitive. An exact ID wins; a bare name is accepted
only when exactly one component has that name across the whole catalog.

For example, `code-review` is ambiguous because different collections and
kinds use it. The error lists matching IDs. Choose the desired full ID;
there is no implicit source priority, and search filters do not carry over
into a later `show` call.

## Read instructions and resolve supporting files

```sh
parsimony skillmaster show matt:skill:engineering/tdd
parsimony skillmaster show ecc:skill:python-patterns
parsimony skillmaster path ecc:skill:python-patterns
```

Use the file path printed by `show` for relative links such as
`references/example.md`. Use the printed source root for source-repository
paths such as `scripts/catalog.js`. References to the project under review
continue to mean your working repository.

An upstream snippet may assume a separately installed ECC root. Replace
those source paths with the printed root before running it manually. The
execution bridge sets ECC root variables automatically for its child process.
It does not rewrite all embedded paths, commands or host-specific instructions.

Catalog JSON records `experimental` and `disable_model_invocation` flags.
Matt's `in-progress` skills are marked experimental. Explicit-only workflows
should be selected because the user requested them; discovery metadata is not
a host-enforced permission gate. The original skill remains authoritative for
its prerequisites and workflow details, within the user's task scope.

## Invoke an optional tool

ECC's original CLI is available through:

```sh
parsimony skillmaster ecc -- --help
parsimony skillmaster ecc -- catalog profiles
```

Inspect a catalogued script, then invoke it if appropriate:

```sh
parsimony skillmaster show ecc:script:catalog
parsimony skillmaster exec ecc:script:catalog -- profiles
```

`exec` accepts only components whose kind is `script`. A skill, command
document or agent definition cannot be executed with `exec`.

| File extension | Interpreter |
|---|---|
| `.py` | The same Python executable running Parsimony |
| `.js`, `.mjs` | `node` found on PATH |
| `.sh` | `bash` found on PATH |
| `.ps1` | `pwsh -File`, with `pwsh` found on PATH |

The bridge forwards arguments as an array without adding a shell wrapper,
inherits terminal input/output, and uses the caller's target working directory.
The first optional `--` after `ecc` or after the `exec` ID is removed before
forwarding. Quote values containing spaces according to your shell.

To work on a different project, place Parsimony's global options first:

```sh
parsimony --cwd /path/to/project --host codex skillmaster ecc -- catalog profiles
```

`--host` selects Parsimony's host context. It does not convert an imported
workflow into that host's native API. `--cwd` also determines the execution
directory for a child tool; it does not move the bundled resources.

For ECC children, the bridge sets `CLAUDE_PLUGIN_ROOT`, `PLUGIN_ROOT` and
`ECC_ROOT` to the bundled ECC root. For other source collections it sets
`SKILLMASTER_SOURCE_ROOT`. These changes affect the child environment, not
the parent shell. Other environment values are inherited.

### Dependencies, state and external effects

The catalog does not install optional dependencies. Inspect the relevant
`package.json`, `pyproject.toml`, skill instructions and script imports first.
Installing packages or invoking an upstream installer is a separate operation
that may execute upstream code and change files.

Optional tools retain their upstream behaviour. They may call a model or
service, use credentials, write their own state outside `~/.parsimony`, install
software or edit the target project. Parsimony does not sandbox the child,
account for all its costs, or apply the optimisation runtime's configuration
to it. `PARSIMONY_DISABLE` is not an execution block on these commands.
See [Security](../SECURITY.md#skillmaster-workflows-and-optional-tools).

## Verify resources and interpret results

```sh
parsimony skillmaster verify
```

This reads the files listed in `snapshot.json` and compares their bytes with
the recorded SHA-256 values. It reports missing or changed files. It does not
execute them, authenticate their publisher, validate their behaviour, check
recorded executable bits, or detect every extra file added beside them.

| Exit status | Meaning |
|---|---|
| `0` | Reading/search completed, or verification matched; an empty search is also successful |
| `1` | Snapshot verification failed |
| `2` | Usage, resolution, path, runtime or launch error handled by the catalog CLI |
| Child status | For `ecc` and `exec`, the child tool's status is returned; it can also be 1 or 2 |
| `128 + signal` | A child terminated by a signal is normalised to this status |

Detailed [troubleshooting](TROUBLESHOOTING.md) covers common messages and
repair choices. Missing source files and licence provenance are documented
in the [integration review](SKILLMASTER-INTEGRATION.md). The supplied
snapshots are fixed local copies; there is no automatic Skillmaster update.
