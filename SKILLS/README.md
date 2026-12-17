# Skills

Each `*.md` file is one prompt source. Use Agent Skills YAML frontmatter with a matching `name` and a clear `description`, followed by the prompt body. For example, `SKILLS/audit.md` generates a skill named `audit`.

Install or refresh the set with:

```sh
./install.sh --skills-only
```

Windows PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -SkillsOnly
```

The prompts are copied into Claude Code's `~/.claude/skills/<name>/SKILL.md` and Codex's `~/.agents/skills/<name>/SKILL.md` user directories.
