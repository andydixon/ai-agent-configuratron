"""`parsimony install` and `parsimony uninstall`: register the plugin with each agent, or write
the coding policy as a rule file into a project, and take either back.

Every change is shown first and nothing is done without `--yes`. The installer registers the
plugin through each agent's own plugin command, so the agent keeps its own settings and its own
record of what is installed; it edits no agent settings file itself. Rule files are written only
where no file exists or the file is already Parsimony's; a shared file (AGENTS.md, GEMINI.md)
keeps everything outside Parsimony's marked section. Uninstall never deletes Parsimony's state
(`~/.parsimony`) unless asked with `--purge`.
"""
import contextlib
import os
import shutil
import subprocess
import tempfile

from .. import __version__
from ..policy import rules

NAME = "parsimony"
REF = f"{NAME}@{NAME}"


def checkout():
    """The repository this package runs from, when it is a checkout that carries the
    marketplace (an agent installs from it); else None."""
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ok = os.path.isfile(os.path.join(root, ".claude-plugin", "marketplace.json")) and \
        os.path.isdir(os.path.join(root, "plugin"))
    return root if ok else None


# agent: (binary, install commands, uninstall commands); REPO is the checkout. An agent whose
# plugin system needs more than commands has a note instead (`MANUAL`).
AGENTS = {
    "claude": ("claude", [["claude", "plugin", "marketplace", "add", "REPO"],
                          ["claude", "plugin", "install", REF]],
               [["claude", "plugin", "uninstall", REF],
                ["claude", "plugin", "marketplace", "remove", NAME]]),
    "codex": ("codex", [["codex", "plugin", "marketplace", "add", "REPO"],
                        ["codex", "plugin", "add", REF]],
              [["codex", "plugin", "remove", REF],
               ["codex", "plugin", "marketplace", "remove", NAME]]),
    "copilot": ("copilot", [["copilot", "plugin", "marketplace", "add", "REPO"],
                            ["copilot", "plugin", "install", REF]],
                [["copilot", "plugin", "uninstall", REF],
                 ["copilot", "plugin", "marketplace", "remove", NAME]]),
    "grok": ("grok", [["grok", "plugin", "marketplace", "add", "REPO"],
                      ["grok", "plugin", "install", NAME]],
             [["grok", "plugin", "uninstall", NAME],
              ["grok", "plugin", "marketplace", "remove", NAME]]),
}
MANUAL = {
    "pi": "pi install git:<the repository's URL>, or `pi -e REPO/plugin/pi/parsimony.ts`",
    "opencode": "ln -s REPO/plugin/opencode/parsimony.ts ~/.config/opencode/plugins/",
    "hermes": "ln -s REPO/plugin/hermes ~/.hermes/plugins/parsimony && "
              "hermes plugins enable parsimony && hermes gateway restart",
    "cursor": "python REPO/scripts/build_plugin.py --out ~/.cursor/plugins/local/",
    "antigravity": "python REPO/scripts/build_plugin.py --out dist/marketplace && "
                   "agy plugin install dist/marketplace/parsimony",
}


def detected():
    """The agents with a plugin command on PATH."""
    return [a for a, (binary, _i, _u) in AGENTS.items() if shutil.which(binary)]


def agent_steps(agent, uninstall=False):
    """(commands to run, or None, and a note) for one agent."""
    repo = checkout() or "<a clone of the Parsimony repository>"
    if agent in MANUAL:
        return None, "run yourself: " + MANUAL[agent].replace("REPO", repo)
    _binary, inst, uninst = AGENTS[agent]
    if not uninstall and not checkout():
        return None, ("this Parsimony is not a repository checkout; clone the repository and "
                      "run `parsimony install` from it")
    return [[repo if w == "REPO" else w for w in c] for c in (uninst if uninstall else inst)], ""


def rule_change(tool, project, mode, uninstall=False):
    """(path, new content or None to delete, reason) for one rule file, or None for no change.
    Raises ValueError when the file exists and is not Parsimony's to change."""
    rel, _front, shared = rules.RULES[tool]
    path = _inside(project, rel)
    try:
        with open(path, encoding="utf-8") as fh:
            old = fh.read()
    except FileNotFoundError:
        old = None
    if shared:
        new = rules.merge(old, "off" if uninstall else mode, __version__)
        if (old or "") == new:
            return None
        return path, (new if new.strip() else None), "Parsimony's marked section"
    if old is not None and rules.MARK not in old:
        raise ValueError(f"{path} exists and was not written by Parsimony; leaving it alone")
    if uninstall:
        return (path, None, "Parsimony's rule file") if old is not None else None
    new = rules.standalone(tool, mode, __version__)
    return None if old == new else (path, new, "Parsimony's rule file")


def _inside(project, rel):
    """`project/rel`, refusing a symbolic link anywhere on the way: a cloned repository could
    point `AGENTS.md` or `.cursor` elsewhere, so that writing the rule overwrites another file
    or reading it copies one (a credentials file, say) into the project."""
    project = os.path.realpath(project)
    path = project
    for part in rel.split("/"):
        path = os.path.join(path, part)
        if os.path.islink(path):
            raise ValueError(f"{path} is a symbolic link; leaving it alone")
    if os.path.commonpath([project, os.path.realpath(path)]) != project:
        raise ValueError(f"{path} is outside {project}; leaving it alone")
    return path


def apply_rule(path, content):
    if content is None:
        os.remove(path)
        return
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    # mkstemp creates a new file (O_EXCL), so no planted link can redirect the write.
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".parsimony-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.remove(tmp)
        raise


def run(args, mode, state_root):
    """The `install` / `uninstall` command. Returns the exit status."""
    uninstall = args.cmd == "uninstall"
    verb = "uninstall" if uninstall else "install"
    agents = args.agent or ([] if args.rules else detected())
    plan, notes, problems = [], [], []
    for agent in agents:
        if agent not in AGENTS and agent not in MANUAL:
            problems.append(f"unknown agent {agent!r}; known: "
                            + ", ".join(sorted(set(AGENTS) | set(MANUAL))))
            continue
        cmds, note = agent_steps(agent, uninstall)
        if cmds:
            plan += [("run", c) for c in cmds]
        if note:
            notes.append(f"{agent}: {note}")
    for tool in args.rules or ():
        if tool not in rules.RULES:
            problems.append(f"unknown rules target {tool!r}; known: {', '.join(rules.RULES)}")
            continue
        try:
            change = rule_change(tool, args.cwd, mode, uninstall)
        except ValueError as e:
            problems.append(str(e))
            continue
        if change:
            plan.append(("write" if change[1] is not None else "delete", change))
    if uninstall and args.purge:
        plan.append(("purge", state_root))
    if not uninstall and "claude" in agents:
        from .cli import _overlapping_plugins
        for host, names in _overlapping_plugins().items():
            notes.append(f"{host}: {', '.join(names)} also installed; Parsimony replaces them, "
                         f"so uninstall them to avoid a doubled policy or double compression")
    if not agents and not args.rules:
        notes.append("no agent with a plugin command found on PATH; name one with --agent, or "
                     "write a rule file with --rules " + "|".join(rules.RULES))
    for p in problems:
        print("refused: " + p)
    for n in notes:
        print(n)
    if not plan:
        print(f"nothing to {verb}")
        return 1 if problems else 0
    print(f"parsimony {verb} will:" if args.yes else f"parsimony {verb} would (add --yes to do it):")
    for kind, what in plan:
        if kind == "run":
            print("  run    " + " ".join(what))
        elif kind == "purge":
            print(f"  delete {what} (all of Parsimony's state: learned facts, history, savings)")
        else:
            print(f"  {kind:<6} {what[0]} ({what[2]})")
    if not args.yes:
        return 1 if problems else 0
    failed = 0
    for kind, what in plan:
        if kind == "run":
            r = subprocess.run(what, check=False)
            if r.returncode:
                failed += 1
                print(f"failed ({r.returncode}): {' '.join(what)}")
        elif kind == "purge":
            shutil.rmtree(what, ignore_errors=True)
        else:
            try:
                apply_rule(what[0], what[1])
            except (OSError, ValueError) as e:
                failed += 1
                print(f"failed: {what[0]}: {e}")
    if not uninstall and any(k == "run" for k, _ in plan):
        print("start a new session in each agent; check with `/parsimony:status` (Codex: "
              "`$parsimony:status`, after trusting its hooks), or `parsimony doctor`")
    return 1 if failed or problems else 0
