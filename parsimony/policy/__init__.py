"""The coding policy: what the agent is told about how to change code, at each level.

Adapted from Ponytail (MIT, `hooks/ponytail-instructions.js` and `ponytail-config.js`): the
level filter and the stand-alone deactivation phrases are ported; the text is `POLICY.md`.

Levels: `lite`, `full` (the default), `ultra`, `off`. The level comes from the configuration
(`policy`, resolved once in `runtime.config`), and a session may switch it for itself with
`/parsimony:mode <level>` (`parse_command`). `off` silences the policy only: learning,
compression, tool pruning and the loop guard keep their own settings.
"""
import os
import re

MODES = ("off", "lite", "full", "ultra")
DEFAULT_MODE = "full"

_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "POLICY.md")
_HEADER = "PARSIMONY POLICY ACTIVE (level: {mode})"

# Used only when POLICY.md cannot be read: the core of the rules, so a broken install never
# leaves the agent without them.
_FALLBACK = (
    "Write as little code as the task allows, but solve the whole problem correctly. Read the "
    "code and every caller first. Prefer, in order: not building it, what the codebase already "
    "has, the standard library, an installed dependency, one clear line, the minimum that "
    "works. Never cut validation at trust boundaries, authorisation, security, error handling "
    "that prevents data loss, accessibility, or anything the user asked for. Non-trivial logic "
    "gets one focused test. Report what you verified and what you did not."
)


def normalise(mode):
    """`mode` as one of `MODES`, or None."""
    m = str(mode or "").strip().lower()
    return m if m in MODES else None


def _filter(body, mode):
    """The policy text for one level: the level table keeps only that level's row. Ported from
    Ponytail's `filterSkillBodyForMode`; a row whose label is not a level is kept verbatim."""
    out = []
    for line in body.splitlines():
        label = re.match(r"^\|\s*\*\*(.+?)\*\*\s*\|", line)
        if label and normalise(label.group(1)) and normalise(label.group(1)) != mode:
            continue
        out.append(line)
    return "\n".join(out).strip()


def render(mode):
    """What is put in the agent's context for `mode`; "" for `off`."""
    mode = normalise(mode) or DEFAULT_MODE
    if mode == "off":
        return ""
    try:
        with open(_PATH, encoding="utf-8") as fh:
            body = fh.read()
        body = re.sub(r"^# .*\n+", "", body, count=1)      # the file's own title
        text = _filter(body, mode)
    except OSError:
        text = _FALLBACK
    return _HEADER.format(mode=mode) + "\n\n" + text


# Prompts that switch the level for the session. Whole-message matches only: Ponytail matched a
# phrase anywhere at first, and "add a normal mode toggle" then turned it off mid-task.
_COMMAND = re.compile(r"^[/$@]parsimony(?::mode|\s+mode)(?:\s+(.*))?$", re.I)
_DEACTIVATE = ("stop parsimony", "parsimony off", "normal mode")


def parse_command(prompt):
    """What a prompt asks of the policy, or None for an ordinary prompt:

        ("set", level)      -- `/parsimony:mode ultra` (Claude Code / Copilot), `$parsimony:mode
                               ultra` (Codex), `/parsimony mode ultra` (Pi, opencode)
        ("default", level)  -- `/parsimony:mode default ultra`: also the user's default
        ("show", None)      -- `/parsimony:mode` with no level
        ("set", "off")      -- the whole message is "stop parsimony", "parsimony off" or
                               "normal mode"
        ("invalid", text)   -- a mode command naming no level
    """
    text = str(prompt or "").strip()
    if text.lower().rstrip(".!? ") in _DEACTIVATE:
        return ("set", "off")
    m = _COMMAND.match(text)
    if not m:
        return None
    args = (m.group(1) or "").split()
    if not args:
        return ("show", None)
    if args[0].lower() == "default" and len(args) == 2 and normalise(args[1]):
        return ("default", normalise(args[1]))
    if len(args) == 1 and normalise(args[0]):
        return ("set", normalise(args[0]))
    return ("invalid", " ".join(args))


def switch_text(mode, persisted=False):
    """The context a mode switch delivers: the confirmation, and the new level's rules (the
    session-start text was rendered for the old level)."""
    where = " It is now also your default for new sessions." if persisted else ""
    if mode == "off":
        return ("PARSIMONY POLICY OFF for the rest of this session: stop applying the Parsimony "
                "coding policy. Parsimony's other mechanisms are unchanged." + where +
                " Confirm in one short line.")
    return (f"PARSIMONY POLICY CHANGED (level: {mode}).{where} Confirm in one short line, then "
            f"follow this level from now on.\n\n" + render(mode))
