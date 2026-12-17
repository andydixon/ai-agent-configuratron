# Agent token economy

Install three upstream plugins for Claude Code and Codex, then publish the prompts in `SKILLS/` as user-level skills for both agents.

The setup is balanced for lower token use while keeping safety and useful detail:

- **TokenEconomizer** keeps its upstream defaults: evidence-based tool pruning and a failure-loop guard are enabled; paid micro-skill proposals stay off.
- **Token-Saver** keeps its upstream balanced defaults. Claude Code compresses eligible shell output automatically. Codex receives a short global instruction to use Token-Saver's wrapper for verbose, bounded diagnostic commands.
- **Ponytail** stays at its normal default level. It guides the agent to reuse existing code and keep validation, tests, security checks, and error handling.

## Install

Requirements: Git and at least one of Claude Code or Codex CLI. The installers are shell and PowerShell; TokenEconomizer and Token-Saver themselves still need Python 3.10+ at runtime because their upstream hooks and wrapper use Python. Plugin commands run only for agents found on `PATH`.

macOS or Linux:

```sh
chmod +x install.sh
./install.sh --dry-run
./install.sh
```

Windows PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -DryRun
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
```

Each script can install and update. Re-running it fast-forwards the managed upstream checkouts, refreshes plugin marketplaces, updates Claude Code plugins, and resyncs skills. Codex exposes marketplace refresh rather than a separate CLI plugin-update command, so the script refreshes its marketplaces and plugin files through that supported path. The TokenEconomizer and Token-Saver checkouts are stored under `~/.local/share/agent-token-economy/upstream/` on macOS/Linux and `%LOCALAPPDATA%\agent-token-economy\upstream\` on Windows. Keep them in place because installed plugins and wrapper instructions may refer to them. Claude's plugin manager fetches Token-Saver and Ponytail from their upstream marketplaces; Codex installs Ponytail from its marketplace.

Claude Code plugins are installed at user scope. Codex plugins and marketplaces are installed in the user's Codex configuration. Skills are copied to `~/.claude/skills/` and `~/.agents/skills/`, so they are discoverable in projects opened by those local applications.

Existing skill folders with the same name are backed up under the installer's `skill-backups/` data directory before replacement (`~/.local/share/agent-token-economy/` on macOS/Linux, `%LOCALAPPDATA%\agent-token-economy\` on Windows). Existing Codex instructions are preserved; only the section between this installer's markers is updated. Existing Token-Saver settings are preserved, and missing settings receive upstream defaults.

## One-time activation

After setup, open a fresh session in each agent. Review and trust the requested plugin hooks when the host prompts. Then, once per machine, run the TokenEconomizer catalog refresh in each host so it has evidence for tool pruning:

- Claude Code: `/tokeneconomizer:toolprune refresh-catalog`
- Codex: `$tokeneconomizer:toolprune refresh-catalog`

In Codex, open `/hooks` and trust Ponytail's two lifecycle hooks if prompted. TokenEconomizer only prunes tools after it has enough evidence across sessions; those changes are reversible from the plugin's `toolprune` command.

## Scope and limits

These are local Claude Code and Codex CLI/desktop plugins. They do not install into ordinary Claude.ai web chats or ChatGPT web chats. Claude cloud sessions and remote environments do not automatically share local files or locally installed hooks.

Token-Saver does not currently provide a native Codex plugin or hook. The installer adds its supported wrapper guidance to Codex's global `AGENTS.md` (or `AGENTS.override.md` when that file takes precedence). Codex may use the wrapper for eligible verbose commands; it does not intercept every command. Exact reads and commands where full output matters should stay unwrapped.

Upstream plugin marketplaces and the two support checkouts follow upstream's `main` branch. Re-running the installer updates the checkouts; plugin updates can also be managed through each host's plugin interface. Review upstream changes as you would any third-party plugin update.

## Add a skill

Add one Markdown file per skill under `SKILLS/`, such as `SKILLS/audit.md`. Include standard Agent Skills frontmatter and instructions:

```markdown
---
name: audit
description: Use when you need a focused review of a code change for correctness and risk.
---

Instructions for the agent go here.
```

The filename (without `.md`) must match `name`. Run `./install.sh --skills-only` or `powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -SkillsOnly` to copy it into both global skill folders. Keep `description` specific so the agent can select the skill when it fits the request.

## Maintainer commands

```sh
./install.sh --skills-only
./install.sh --plugins-only
```

Equivalent PowerShell options:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -SkillsOnly
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -PluginsOnly
```

The installer does not remove skills that were previously installed and later deleted from `SKILLS/`; remove those folders manually if you no longer want them.
