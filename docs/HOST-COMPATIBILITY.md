# Host compatibility

What Parsimony does on each agent, and how sure we are. Three levels of evidence are kept apart:

- **verified live**: run in the real agent for Parsimony, on the version named;
- **inherited**: behaviour of TokenEconomizer's runtime that its authors verified on the versions in their README (listed below), which Parsimony keeps unchanged;
- **tested**: covered by Parsimony's automated tests against the agent's documented payload and answer shapes, but not yet run in that agent.

Nothing here is claimed beyond that.

## Skillmaster addition

The `skillmaster` skill uses the same shared skill packaging as Parsimony's
existing review skills; Codex receives a generated copy. Pi's manifests now
include the shared skills directory. Other hosts can use the terminal catalog.
The catalog and standalone plugin bundle are covered by automated checks;
none of the imported workflows has been verified live across all hosts.
Upstream instructions may require tools, MCP servers, dependencies or agent
capabilities absent from a particular host. Specialist agent definitions are
catalog resources, not automatically registered host agents. Imported hooks
and host configurations remain inactive.

## Feature matrix

| Agent | Coding policy | Policy in subagents | Automatic compression | `parsimony run` | Learned facts | Tool pruning | Loop guard | Commands |
|---|---|---|---|---|---|---|---|---|
| Claude Code | yes | yes (`SubagentStart`) | **yes** | yes | yes | yes (tools) | yes | `/parsimony:*` |
| Codex | yes | yes (`SubagentStart`) | no: hooks cannot replace output | yes | yes | yes (capabilities in `.codex/config.toml`) | yes | `$parsimony:*` skills |
| Copilot CLI | yes | no event | no | yes | yes | yes (MCP servers) | yes | `/parsimony:*` |
| Grok Build (experimental) | from the first tool call | no | no | yes | from the first tool call | no | yes | terminal |
| Pi | yes | no | no | yes | yes | no | yes | `/parsimony` |
| opencode (experimental) | yes | no | no | yes | yes | no | yes | terminal |
| Hermes Agent (experimental) | yes | no | no | yes | yes | no | yes | terminal |
| Cursor Agent (experimental) | yes | no | no | yes | yes | no | partial (see below) | terminal |
| Antigravity CLI (experimental) | yes | no | no | yes | local facts only | no | no model judge | terminal |
| Windsurf, Cline, Kiro, Gemini CLI, Cursor editor rules, Copilot editor instructions, any `AGENTS.md` reader | rule file (`parsimony install --rules`) | as the tool applies rules | no | yes, if the agent runs it | no | no | no | none |

"Automatic compression" needs a hook that can replace a tool's result after it ran. Among these agents, only Claude Code documents one for built-in tools (`PostToolUse` `hookSpecificOutput.updatedToolOutput`). Parsimony never uses the other route, rewriting the command before it runs, because on Claude Code and Codex that requires approving the command (`permissionDecision: "allow"`), which bypasses the user's permission check.

## Evidence

### Claude Code

- **Verified live on 2.1.322** (2026-11-10). We ran a headless session (`claude -p`, Haiku) with the plugin loaded from the checkout (`--plugin-dir plugin`) and the upstream plugins disabled, in a scratch repository with 400 changed files. The model received the coding policy at session start. `git diff --stat` (6,837 characters) reached it as 66 characters plus the `[parsimony]` footer. The command was not rewritten, and `errors.log` stayed empty.
- `claude plugin validate` passes for `plugin/` and for the marketplace (2.1.322).
- **Tested**: `SubagentStart` context, mode switches, failure and interruption handling, raw escape, minimum saving.
- **Inherited**: everything else TokenEconomizer verified on 2.1.300 to 2.1.310.

### Codex

- **Version examined: 0.167.0** (installed locally). Strings in the binary show that `updatedInput` without `permissionDecision: "allow"` is an error, and that `PostToolUse` output replacement is accepted only for MCP tools (`updatedMCPToolOutput`). So Codex gets `parsimony run` and the master skill tells the model when to use it.
- **Tested**: `parsimony run` keeps exit status, quoting and output, and works when the state directory is read-only (Codex's sandbox): output and exit status are unchanged and nothing is printed about the failed write. The `SubagentStart` answer has the documented shape.
- **Verified live on 0.167.0** (2026-11-10), with `PARSIMONY_CODEX_E2E=1 pytest tests/test_codex_cli.py`. Codex installed the plugin from the marketplace, as the README says, and its install copy found the package. A `codex exec` session ran `SessionStart`, `UserPromptSubmit` and `Stop`, and the session was folded into what is learned. The request Codex sent to the model contained the coding policy. The model was a local stand-in that gives a canned answer (temporary `CODEX_HOME`, no account, no model call), so tool calls, `$parsimony:*` skills and `SubagentStart` were not exercised.
- **Inherited**: TokenEconomizer verified hooks, skills and tool pruning on 0.153.1 to 0.164.0. Codex before 0.141.0 runs no plugin hooks.

### Copilot CLI, Pi, Grok Build, opencode, Hermes Agent, Cursor Agent, Antigravity CLI

- **Inherited** from TokenEconomizer, which verified them on: Copilot CLI 1.0.83 to 1.0.102; Pi 1.2.0 to 1.3.0 (0.99.x by loading the extension by path); Grok Build 1.0.70; opencode 1.19.5 and 2.2.0; Hermes Agent 0.22.5 (classic CLI and one-shot runs); Cursor 3.24.9 and `cursor-agent` 2026.11.05 (macOS and Linux; `beforeSubmitPrompt` and `stop` were not delivered headless, so turn tracking is partial); Antigravity `agy` 1.5.1 (macOS and Linux; no model calls).
- The coding policy uses the same session-start context those agents were verified to deliver for learned facts, so it reaches the model where facts do. Grok delivers it with the session's first tool call.
- **Not yet verified live** for Parsimony on any of them; none was installed on the development machine.

### Antigravity: compression deferred

Token-Saver compressed Antigravity output in an `AfterTool` hook by answering `deny` with the compressed text as the reason. Parsimony does not: the model would be told that a successful command was denied. See [UPSTREAM-MAP.md](UPSTREAM-MAP.md).

### Rule-file agents

`parsimony install --rules <tool>` writes the policy where each tool documents it reads project rules: `.cursor/rules/*.mdc` (`alwaysApply`), `.windsurf/rules/*.md` (`trigger: always_on`), `.clinerules/`, `.kiro/steering/` (`inclusion: always`), `GEMINI.md`, `.github/instructions/*.instructions.md` (`applyTo: "**"`) and `AGENTS.md`. These formats follow each tool's documentation. They were not loaded in each tool during development.

## Platforms

The 2026-11-16 maintenance pass exercised host protocol and packaging tests
on macOS with Python 3.12.16 and Node 24.22.1. POSIX launchers now probe for
Python 3.10 or newer, skip unusable shims, and honour `PARSIMONY_PYTHON`.
Codex worktree trust follows its main checkout unless the worktree has its
own trust entry. Antigravity's existing transcript reader recognises Desktop
`write_file` and `edit_file` names. These are automated checks; no additional
live agent sessions or native Windows validation were performed. Factory
Droid support and upstream's new native Windows launchers remain deferred.

Linux and macOS. Windows works on Claude Code, Codex (through `commandWindows`), Copilot CLI and Pi with Git for Windows' `sh`, as inherited from TokenEconomizer; Cursor and Antigravity run hook commands through PowerShell or `cmd` and are not supported on Windows.
