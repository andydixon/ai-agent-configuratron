#!/usr/bin/env python3
"""Generate every host's packaging from one specification.

    python scripts/generate_plugin.py           write the files
    python scripts/generate_plugin.py --check   exit 1 if any file is out of date (CI)

One place holds the plugin's identity, its commands and each host's hook events; this script
writes from it:

  * the manifests: Claude Code (`plugin/.claude-plugin`), Codex (`.codex-plugin`), Copilot CLI
    (`.github/plugin`), Cursor (`.cursor-plugin`), Antigravity (`.antigravity-plugin`), Pi
    (`plugin/package.json` and the root `package.json`), and the marketplace
    (`.claude-plugin/marketplace.json`, which Claude Code, Codex, Copilot and Grok read);
  * the hook files: `plugin/hooks/*.json` and Antigravity's `plugin/hooks.json`;
  * the commands: Claude Code / Copilot slash commands (`plugin/slash-commands/`) and Codex's
    command skills (`plugin/codex-skills/`), which also receive copies of the shared skills in
    `plugin/skills/` (Codex reads one skills folder; the others read `skills/` by convention);
  * policy-only rule files for agents without hooks (`integrations/rules/`), rendered from
    `parsimony/policy/POLICY.md` at the default level.

Hand-written and not generated: the launchers (`plugin/scripts/`), the Pi, opencode and Hermes
adapters (code, not configuration), and the skills in `plugin/skills/`.
"""
import argparse
import json
import os
import shutil
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = os.path.join(REPO, "plugin")
sys.path.insert(0, REPO)

from parsimony import __version__  # noqa: E402
from parsimony import policy  # noqa: E402

NAME = "parsimony"
LICENCE = "AGPL-3.0-or-later AND Apache-2.0 AND MIT"
AUTHOR = {"name": "Parsimony contributors"}
SUMMARY = ("Cut token, compute and tool waste in coding agents without trading away correctness, "
           "security or your permission controls.")
DESCRIPTION = (SUMMARY + " A coding policy for the smallest complete change, compression of "
               "noisy command output, repository facts learned locally, tool-pruning proposals "
               "and a failure-loop guard.")
KEYWORDS = ["tokens", "cost", "context", "compression", "coding-policy", "hooks",
            "tool-pruning", "failure-loops"]

# ---- commands -----------------------------------------------------------------------------
# name: (description, argument hint or None, extra instruction, writes state)
# Each runs `parsimony <name> [ARGS]`. Skills (review, audit, debt and the master skill) are not
# commands: they live in plugin/skills/.
COMMANDS = {
    "status": ("Show what Parsimony has learned for this repository, what it has done, and "
               "what its sessions cost", None, "", False),
    "config": ("Show or change Parsimony's settings: the policy level, compression, learning, "
               "tool pruning, the loop guard",
               "[show | set KEY=VALUE ... [--global] | unset KEY ... [--global]]",
               "It changes a setting only when I typed `set` or `unset`; never add them "
               "yourself. If a setting was rejected, say why in one sentence.", True),
    "mode": ("Show or set the Parsimony coding policy level (lite, full, ultra, off)",
             "[lite | full | ultra | off | default LEVEL]",
             "A level by itself applies to this session only; `default LEVEL` also saves it "
             "for new sessions. Then follow the policy at the new level.", True),
    "learn": ("Show the repository facts Parsimony learned and injects at session start",
              None, "", False),
    "tools": ("Review the tools Parsimony proposes to leave out of this repository's "
              "sessions, apply the proposal, or give tools back",
              "[show | apply [TOOL ...] | restore [TOOL ...] | refresh-catalog | measure]",
              "It applies or restores only when I typed `apply` or `restore`; never add them "
              "yourself. A change takes effect from the next session.", True),
    "loops": ("Show what the failure-loop guard saw and did in this repository", None, "",
              False),
    "stats": ("Show what Parsimony saved: compressed output, injected facts, pruned tools",
              "[--json]", "", False),
    "doctor": ("Check Parsimony's installation, hooks and state, and say what to fix", None,
               "", False),
    "benchmark": ("Measure compression on Parsimony's corpus, or on a command you name",
                  "[--corpus | COMMAND]", "", False),
    "repos": ("List the repositories Parsimony keeps state for, or merge one into another",
              "[list | merge FROM INTO]", "", True),
}

_CLI = ('cli="${CLAUDE_PLUGIN_ROOT}/scripts/parsimony"; [ -x "$cli" ] || '
        'cli="${PARSIMONY_HOME:-$HOME/.parsimony}/bin/parsimony"; '
        '"$cli" --cwd "$(pwd)" %s')


def slash_command(name):
    desc, hint, extra, _ = COMMANDS[name]
    head = ["---", f"description: {desc}"]
    if hint:
        head.append(f'argument-hint: "{hint}"')
    head.append("---")
    args = " $ARGUMENTS" if hint else ""
    body = []
    if hint:
        body.append('The arguments I typed after the command are: "$ARGUMENTS".')
    body += ["Run this exact command with the Bash tool, then show me its output verbatim in a "
             "code block. Add nothing unless the output contains a warning; then explain the "
             "warning in one sentence.", "", "```", _CLI % (name + args), "```"]
    if extra:
        body += ["", extra]
    return "\n".join(head + body) + "\n"


def codex_skill(name):
    desc, hint, extra, writes = COMMANDS[name]
    args = " ARGS" if hint else ""
    lines = ["---", f'name: "{name}"', "description: >",
             f"  {desc}. Use when the user asks Parsimony to {name}, or for "
             f"`$parsimony:{name}`.", "---", "", f"# Parsimony: {name}", "",
             "Run this command in the repository's root directory:", "", "```",
             f'"${{PARSIMONY_HOME:-$HOME/.parsimony}}/bin/parsimony" --host codex --cwd "$(pwd)"'
             f" {name}{args}", "```", ""]
    if hint:
        lines += [f"ARGS are what the user asked for, from: `{hint}`. With none, leave ARGS "
                  "out.", ""]
    lines.append("Show the output verbatim in a code block. Add nothing unless it contains a "
                 "warning; then explain the warning in one sentence.")
    if extra:
        lines += ["", extra]
    if writes:
        lines += ["", "A command that changes something writes Parsimony's own state under "
                  "`~/.parsimony`, outside the workspace, which the sandbox keeps read-only: run "
                  "it with `sandbox_permissions` set to `\"require_escalated\"` and a one-line "
                  "`justification`, so that Codex asks the user to approve it. Showing needs no "
                  "approval."]
    lines += ["", "The command makes no model call. If the launcher does not exist yet, the "
              "plugin has not run in a session: ask the user to start a new Codex session in "
              "this repository first."]
    return "\n".join(lines) + "\n"


# ---- hooks --------------------------------------------------------------------------------
# Events and timeouts (seconds) per host. No PreToolUse anywhere: Parsimony never blocks or
# rewrites a call. Codex caps SessionEnd at three seconds.
CLAUDE_EVENTS = {"SessionStart": 15, "UserPromptSubmit": 20, "SubagentStart": 10,
                 "PostToolUse": 60, "PostToolUseFailure": 60, "Stop": 10, "SessionEnd": 10}
CODEX_EVENTS = {"SessionStart": 15, "UserPromptSubmit": 10, "SubagentStart": 10,
                "PostToolUse": 60, "Stop": 10, "SessionEnd": 3}
COPILOT_EVENTS = {"SessionStart": 15, "UserPromptSubmit": 20, "PostToolUse": 60,
                  "PostToolUseFailure": 60, "Stop": 10, "SessionEnd": 10}
CURSOR_EVENTS = ("sessionStart", "beforeSubmitPrompt", "postToolUse", "postToolUseFailure",
                 "stop", "sessionEnd")
ANTIGRAVITY_EVENTS = {"SessionStart": 15, "PreInvocation": 10, "Stop": 10}

CODEX_WINDOWS = (
    "python -X --% -u -X utf8 -c e=__import__('os').environ;r=e.get('PLUGIN_ROOT')"
    "or(e['CLAUDE_PLUGIN_ROOT']);s=__import__('sys');"
    "s.argv[:]=[r+'/scripts/bootstrap.py','hook','--host','codex'];"
    "__import__('runpy').run_path(s.argv[0],run_name='__main__')")


def _hooks(events, command, **extra):
    return {"hooks": {e: [{"hooks": [dict({"type": "command", "command": command}, **extra,
                                          timeout=t)]}] for e, t in events.items()}}


def hook_files():
    claude = _hooks(CLAUDE_EVENTS, '"${CLAUDE_PLUGIN_ROOT}/scripts/parsimony-hook"')
    claude = {"description": "Parsimony: the coding policy, learned facts, output compression "
                             "and the failure-loop guard.", **claude}
    return {
        "hooks/hooks.json": claude,
        "hooks/codex-hooks.json": _hooks(
            CODEX_EVENTS, '"${PLUGIN_ROOT:-$CLAUDE_PLUGIN_ROOT}/scripts/parsimony-hook" '
            "--host codex", commandWindows=CODEX_WINDOWS),
        "hooks/copilot-hooks.json": _hooks(
            COPILOT_EVENTS, '"${PLUGIN_ROOT}/scripts/parsimony-hook" --host copilot'),
        "hooks/cursor-hooks.json": {"version": 1, "hooks": {
            e: [{"command": '"${CURSOR_PLUGIN_ROOT}/scripts/parsimony-hook" --host cursor'}]
            for e in CURSOR_EVENTS}},
        "hooks.json": {NAME: {e: [{"type": "command", "command":
                                   f"./scripts/parsimony-hook --host antigravity --event {e}",
                                   "timeout": t}] for e, t in ANTIGRAVITY_EVENTS.items()}},
    }


# ---- manifests ----------------------------------------------------------------------------
def manifests():
    base = {"name": NAME, "version": __version__, "description": DESCRIPTION, "author": AUTHOR,
            "license": LICENCE, "keywords": KEYWORDS}
    codex_desc = DESCRIPTION + (" Codex hooks cannot replace a command's output, so compression "
                                "there is `parsimony run -- <command>`.")
    pi = {"name": NAME, "version": __version__, "private": True,
          "description": "Parsimony for Pi: " + SUMMARY,
          "keywords": ["pi-package"] + KEYWORDS, "license": LICENCE,
          "peerDependencies": {"@earendil-works/pi-coding-agent": "*"}}
    return {
        "plugin/.claude-plugin/plugin.json": dict(base, displayName="Parsimony",
                                                  commands="./slash-commands/"),
        "plugin/.codex-plugin/plugin.json": dict(base, description=codex_desc,
                                                 hooks="./hooks/codex-hooks.json",
                                                 skills="./codex-skills"),
        "plugin/.github/plugin/plugin.json": dict(base, commands="./slash-commands/",
                                                  hooks="hooks/copilot-hooks.json"),
        "plugin/.cursor-plugin/plugin.json": dict(base, hooks="./hooks/cursor-hooks.json"),
        "plugin/.antigravity-plugin/plugin.json": base,
        "plugin/package.json": dict(pi, pi={"extensions": ["./pi/parsimony.ts"]}),
        "package.json": dict(pi, pi={"extensions": ["./plugin/pi/parsimony.ts"]}),
        ".claude-plugin/marketplace.json": {
            "name": NAME, "owner": AUTHOR, "description": "Parsimony: " + SUMMARY,
            "plugins": [{"name": NAME, "source": "./plugin", "description": DESCRIPTION}]},
    }


# ---- rules for agents without hooks -------------------------------------------------------
# path: (front matter or None, where the file goes in a project)
RULES = {
    "AGENTS.md": (None, "AGENTS.md (Codex, opencode, Cursor, Copilot, Windsurf, Zed, Amp and "
                        "others read it)"),
    "cursor/parsimony.mdc": ("description: Parsimony coding policy\nalwaysApply: true",
                             ".cursor/rules/parsimony.mdc"),
    "windsurf/parsimony.md": ("trigger: always_on", ".windsurf/rules/parsimony.md"),
    "cline/parsimony.md": (None, ".clinerules/parsimony.md"),
    "kiro/parsimony.md": ("inclusion: always", ".kiro/steering/parsimony.md"),
    "gemini/GEMINI.md": (None, "GEMINI.md"),
    "copilot/parsimony.instructions.md": ('applyTo: "**"',
                                          ".github/instructions/parsimony.instructions.md"),
}


def rule_files():
    text = policy.render(policy.DEFAULT_MODE)
    text = text.replace("Switch level with `/parsimony:mode lite|full|ultra|off` (on Codex "
                        "`$parsimony:mode`, elsewhere `parsimony mode`).",
                        "Change the level with `parsimony mode default <level>` and regenerate "
                        "this file with `parsimony install --rules`.")
    out = {}
    for path, (front, dest) in RULES.items():
        note = (f"<!-- Generated by Parsimony {__version__} from parsimony/policy/POLICY.md. "
                f"Install as {dest}. -->")
        head = f"---\n{front}\n---\n\n" if front else ""
        out["integrations/rules/" + path] = head + note + "\n\n" + text + "\n"
    return out


# ---- write / check ------------------------------------------------------------------------
def _dump(doc):
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def outputs():
    """{repository-relative path: text} for every generated file."""
    out = {path: _dump(doc) for path, doc in manifests().items()}
    out.update({"plugin/" + path: _dump(doc) for path, doc in hook_files().items()})
    for name in COMMANDS:
        out[f"plugin/slash-commands/{name}.md"] = slash_command(name)
        out[f"plugin/codex-skills/{name}/SKILL.md"] = codex_skill(name)
    skills = os.path.join(PLUGIN, "skills")
    for name in sorted(os.listdir(skills)) if os.path.isdir(skills) else ():
        src = os.path.join(skills, name, "SKILL.md")
        if os.path.isfile(src):
            with open(src, encoding="utf-8") as fh:
                out[f"plugin/codex-skills/{name}/SKILL.md"] = fh.read()
    out.update(rule_files())
    return out


GENERATED_DIRS = ("plugin/slash-commands", "plugin/codex-skills", "integrations/rules")


def _stale(out):
    """Generated directories' files that the specification no longer produces."""
    for top in GENERATED_DIRS:
        for root, _dirs, files in os.walk(os.path.join(REPO, top)):
            for f in files:
                rel = os.path.relpath(os.path.join(root, f), REPO).replace(os.sep, "/")
                if rel not in out:
                    yield rel


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="report differences, write nothing")
    args = ap.parse_args(argv)
    out = outputs()
    differ = []
    for rel, text in sorted(out.items()):
        path = os.path.join(REPO, rel)
        try:
            with open(path, encoding="utf-8") as fh:
                same = fh.read() == text
        except OSError:
            same = False
        if same:
            continue
        differ.append(rel)
        if not args.check:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
    stale = list(_stale(out))
    for rel in stale:
        differ.append(rel + " (no longer generated)")
        if not args.check:
            path = os.path.join(REPO, rel)
            os.remove(path)
            parent = os.path.dirname(path)
            if not os.listdir(parent):
                shutil.rmtree(parent)
    for rel in differ:
        print(("out of date: " if args.check else "wrote: ") + rel)
    if args.check and differ:
        print("run: python scripts/generate_plugin.py", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
