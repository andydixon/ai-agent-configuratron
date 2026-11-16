# Security and threat model

Parsimony runs inside your coding agent, on every session start, prompt, tool result and session end. It sees your prompts, your commands' output and your repositories, and it can add text to what the model reads. This document says what it protects, from whom, how, and where the limits are.

The automatic optimisation runtime and explicitly invoked Skillmaster tools
have different execution boundaries. The invariants below describe the
runtime. The [Skillmaster section](#skillmaster-workflows-and-optional-tools)
describes what changes when the user chooses an upstream workflow or program.

## Reporting a vulnerability

Please report security problems privately to the maintainers rather than in a public issue. Include the agent and version, Parsimony's version (`parsimony --version`) and commit, and a minimal reproduction.

## What Parsimony must never do

These are the invariants. Each has tests, named in brackets.

1. **Never widen what the agent may do.** Parsimony registers no `PreToolUse` hook on any agent, so it never blocks, rewrites or approves a tool call. Token-Saver's Claude Code hook rewrote commands and answered `permissionDecision: "allow"`, which skipped the user's permission prompt; that hook was removed. Compression happens after the command has run, so the command's text, its permission check, its exit status and its side effects are exactly what they would have been without Parsimony. [`tests/test_plugin_package.py::test_hook_files_run_the_launcher_on_every_event`, `tests/parsimony/test_compression_hook.py`]
2. **Never hide a failure.** A failed command (`PostToolUseFailure`) is never compressed. The loop guard reads the original output before compression replaces it. Processors keep error, failure and warning lines, and the engine restores error lines a processor dropped. Interrupted commands, background commands and images are left alone. [`test_failure_is_never_compressed`, `test_controller_sees_the_original_output`, `test_a_failing_test_survives_compression`, `test_unfinished_or_non_text_results_left_alone`]
3. **Never stop the agent.** The loop guard redirects once and then tells the person how to stop the turn; it never stops it itself (`loopguard=stop` acts as `nudge`).
4. **Never act on untrusted configuration with cost or risk.** A repository's `.parsimony.json` arrives with code you clone. It may only make Parsimony do less than your own settings (a lower policy level, compression or learning off), add tool-pruning protections, and nothing else: it cannot turn on model calls, data retention, automatic tool removal or anything you turned off, tune compression (which includes its error-recovery safety net), or write outside Parsimony's state. Rejected keys are reported at session start. [`tests/parsimony/test_config.py::test_a_repository_file_cannot_add_cost_retention_execution_or_writes`]
5. **Never call a model or the network unless asked.** There is no telemetry and no update check. Model calls (fact proposals with `learning=assisted`, the loop judge with `loopguard_judge=on`) are off by default. When on, they run through the agent's own CLI, are charged to the session's ledger, and run with every tool disabled. [`test_the_loop_judge_makes_no_model_call_unless_asked`, `test_on_never_means_a_model_call_or_an_automatic_write`]
6. **Never fail the agent.** Every hook fails open: on any error it answers `{}` (no change) and records the traceback in `~/.parsimony/errors.log`. A compression error costs only the compression. With no usable Python, the launcher still answers `{}`. [`test_a_compression_error_keeps_the_rest_of_the_answer`, `test_the_launcher_fails_open_without_python`]
7. **Never overwrite what is not Parsimony's.** The installer uses each agent's own plugin commands and edits no agent settings file. Rule files are written only where none exists or the file is Parsimony's; shared files keep everything outside a marked section. Uninstall deletes state only with `--purge`. Tool pruning writes only entries Parsimony added, and `restore` removes only those. [`tests/parsimony/test_install.py`]

## Assets

- **Your source code and command output.** Parsimony reads them in hooks; it does not send them anywhere.
- **Your agent's permission settings.** Tool pruning can add deny entries (only after `tools apply`, or by itself with `toolprune=auto`); it never removes or loosens yours.
- **The model's context.** Parsimony adds text: the policy, learned facts, notices. That text is an instruction channel and is treated as one (below).
- **Local state** in `~/.parsimony`: learned facts, session summaries, costs, the compression audit log and savings database, optional diagnostic snapshots.

## Threats and mitigations

| Threat | Mitigation | Residual risk |
|---|---|---|
| A malicious repository uses `.parsimony.json` to turn on model calls or retention, or to inject instructions | Allowlist of safe keys and values; everything else ignored and reported. The config file holds settings, not text that reaches the model | A repository can make Parsimony do less in its own checkout (for example turn the policy or compression off) |
| Learned facts carry injected instructions (for example from a crafted error message) | Local learning (`envfacts`) builds facts from fixed templates over observed commands and paths, not free text; facts are short and capped in number and size; `parsimony learn` shows them all | With `learning=assisted`, a model proposes facts from session evidence; they pass the same caps but their wording comes from the model |
| Compression drops the line that matters (a security warning, a failing assertion) | Failures are never compressed; error recovery; the footer tells the model output was compressed and how to get all of it (`PARSIMONY_RAW=1`); savings below 10% or 200 characters are not applied | A processor can still drop an informational line the model needed; the model can rerun raw |
| Secrets in command output reach the model or the logs | Processors mask secrets they recognise. Compression adds nothing the command did not print. The audit log records command lines and sizes, never output. Diagnostic snapshots are redacted and off by default | A secret on a command line is recorded in the audit log; the state root is private (0700) |
| Another local user reads Parsimony's state | The state root is created and kept at mode 0700; hook processes run with umask 077; config writes are atomic with mode 0600 | Subfolders created by the compression CLI outside a hook may have default permissions, but sit inside the 0700 root |
| A cloned repository plants symbolic links so that `parsimony install --rules` overwrites, or copies into the project, a file elsewhere | Every path component is checked for symbolic links and the resolved path must stay inside the project; the temporary file is created exclusively (`mkstemp`); malformed Parsimony markers in a shared file are refused rather than guessed at | None known |
| Shell injection through a command or path | No shell string is built from hook input except the user's own command in `parsimony run`, which runs exactly the command given, as the agent would. The bundled launchers quote every path | `parsimony run` is as safe as the command you pass it |
| Resource exhaustion in a hook | Output larger than `compression.max_output_bytes` (10 MB) is not processed; hooks have per-event timeouts; diagnostic history is bounded (at most 168 hours, 1,000 runs) | A pathological input can still cost up to the hook's timeout |
| Concurrent sessions corrupt state | Per-session locks and atomic writes, inherited from TokenEconomizer's runtime | None known |
| The plugin is replaced by a malicious copy | Installs come from your clone; there is no auto-update and no download at run time | You trust the clone you install from, as with any plugin |

## Known limitations

The following limitations describe the optimisation runtime. The optional
upstream-tool boundary is described separately below.

- On agents whose hooks cannot replace a tool's output (Codex, Copilot CLI and others), compression happens only when the agent itself runs `parsimony run -- <command>`.
- Python files in `~/.parsimony/compression/processors/` are loaded as extra compression processors in every hook, as Token-Saver did with its own folder. They are your code, inside the private state root; no configuration can point it elsewhere (`user_processors_dir` is not offered as a setting).
- The audit log keeps command lines (not output) for up to the engine's retention period.
- Upstream code was adapted, not rewritten; its own security properties were reviewed for the paths Parsimony uses (hooks, configuration, compression, installers), not line by line.

## Skillmaster workflows and optional tools

The catalog's `list`, `search`, `show`, `path` and `verify` actions inspect
local resources. They do not register imported hooks, run a skill's procedure,
install dependencies or configure MCP servers. Imported instructions remain
subject to the user's task scope and the host's permissions. A source document
claiming an action is mandatory does not create authorisation for unrelated
publishing, installation, commits, external messages or credential access.

The explicit `skillmaster ecc` and `skillmaster exec` actions launch upstream
programs. The bridge passes argument arrays without a shell wrapper and checks
catalog resource containment. `exec` accepts script entries, rather than
executing a skill or agent document. The child inherits ordinary process
permissions, terminal input/output and environment, with source-root variables
set as documented in the [user guide](docs/SKILLMASTER.md).

This is not a sandbox. A chosen upstream program can launch its own shell,
call services or models, read credentials, change the target project or host
settings, or write upstream-specific state. Such behaviour is not governed by
Parsimony's runtime retention, no-network default or session accounting. It
can also modify the bundled source tree if the process has write access.
`PARSIMONY_DISABLE=1` does not block explicit tool execution.

Review the selected workflow or script and its prerequisites before use. The
upstream snapshots received a structural integration review, not a complete
line-by-line audit of every retained implementation. Host-specific instructions
and optional services have not all been exercised. Existing nested licences
are preserved, but missing root notices and Andy's absent licence declaration
remain recorded in [sources and licences](docs/SOURCES_AND_LICENCES.md).

`skillmaster verify` detects a missing or changed listed resource by comparing
its bytes with `snapshot.json`. It does not authenticate the publisher, prove
behaviour safe, enumerate every extra file or enforce executable permissions.
Someone who can replace both resources and inventory can replace the hashes.
Treat the Git history, source review and distribution channel as part of the
trust decision.

Learned-fact retirement has a separate storage boundary: `learn forget`
stops future injection and records the retired fact for restoration. Its text
can remain in the saved state, earlier model context and original session logs.
It is not secure deletion. Diagnostic clearing and upstream memory facilities
have their own lifecycles.
