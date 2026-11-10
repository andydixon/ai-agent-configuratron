# Modified for Parsimony: adapted from TokenEconomizer (Apache-2.0) tokeneconomizer/plugin/config.py; see docs/SOURCES_AND_LICENCES.md.
"""Parsimony's one configuration resolver: which mechanisms act, and how far each may go.

Adapted from TokenEconomizer's `plugin/config.py` (Apache-2.0); extended by Parsimony with the
coding policy, output compression (Token-Saver's settings), diagnostic history, the opt-in loop
judge and the untrusted in-repository file.

The defaults:

  * policy        = "full"      -- the coding policy (adapted from Ponytail): lite | full | ultra |
                                   off. `off` silences the policy only; every other mechanism
                                   keeps its own setting;
  * compression   = "automatic" -- deterministic local output compression wherever the host lets
                                   a hook replace a finished tool result without touching the
                                   command or its permission check (Claude Code's PostToolUse).
                                   "manual": only through `parsimony run`. "off": never;
  * microskills   = "envfacts"  -- repository learning, local and deterministic (alias `learning`,
                                   values `local` = envfacts, `assisted` = envfacts+distiller).
                                   The distiller calls a model through the agent's own CLI and is
                                   charged to the ledger, so it is never on unless asked for;
  * toolprune     = "propose"   -- evidence-based proposals only; nothing is written to an agent's
                                   settings until the person runs `parsimony toolprune apply`.
                                   "auto" applies a formed proposal once the repository is idle;
  * loopguard     = "nudge"     -- a turn stuck in a failing loop gets one redirect, then a notice
                                   saying how to stop it. The plugin never stops a turn itself;
  * loopguard_judge = "off"     -- without the judge the guard acts on its deterministic backstop
                                   only. "on" lets it ask a model, through the agent's own CLI and
                                   charged to the ledger, whether an earlier troubled turn is stuck;
  * diagnostics   = "off"       -- retained, redacted snapshots of repeated failing runs (Token-
                                   Saver's Delta). When on: 24 hours, 100 runs, both bounded;
  * shadow        = False       -- compute and log every decision without acting on any.

Sources, lowest precedence first:

  1. built-in defaults;
  2. the user file, `<state root>/config.json` (`parsimony config set --global`);
  3. the repository: first `.parsimony.json` in the checkout -- UNTRUSTED, since cloning a
     repository brings it, so only `REPO_FILE_KEYS` are read from it and none of them can add
     cost, retention, code execution or writes to an agent's settings -- then this repository's
     state file `<state root>/repos/<key>/config.json` (`parsimony config set`), which only the
     person writes;
  4. environment variables (`PARSIMONY_POLICY`, `PARSIMONY_COMPRESSION`, ... one per setting;
     `PARSIMONY_COMPRESSION_<NAME>` for a compression tunable; `PARSIMONY_LOOPGUARD_THRESHOLDS`
     takes JSON; `PARSIMONY_DISABLE=1` turns everything off);
  5. session overrides: a policy mode switched inside a session (`/parsimony:mode ultra`) lasts
     for that session only (`controller`).

An invalid value is ignored with a warning recorded in the result rather than raised: a typo in
a config file must not break the agent's hooks, and an ignored value always leaves the safer
default in place. `config set` refuses invalid values outright.
"""
import json
import math
import os
from dataclasses import asdict, dataclass, field, fields

from ..compression import config as _compression_config

POLICY = ("off", "lite", "full", "ultra")
COMPRESSION = ("off", "manual", "automatic")
DIAGNOSTICS = ("off", "on")
JUDGE = ("off", "on")
MICROSKILLS = ("off", "envfacts", "envfacts+distiller", "distiller")
TOOLPRUNE = ("off", "propose", "auto")
LOOPGUARD = ("off", "nudge", "stop")
REPOMAP = ("off", "on", "start")
MODES = ("auto", "interactive", "headless")
AGGR = ("conservative", "default", "aggressive")

# The repository's own settings file, read as untrusted input.
REPO_FILE = ".parsimony.json"

# What `on` turns each mechanism to, and the words read as on / off. `on` never means a setting
# that calls a model or writes an agent's settings by itself.
ON_VALUE = {"microskills": "envfacts", "toolprune": "propose", "loopguard": "nudge",
            "repomap": "on", "compression": "automatic", "diagnostics": "on",
            "loopguard_judge": "on", "policy": "full"}
_ON = ("on", "true", "yes", "1", "enable", "enabled")
_OFF = ("off", "false", "no", "0", "disable", "disabled")
_VALUE_ALIASES = {"loopguard": {"guard": "stop"},
                  "microskills": {"local": "envfacts", "assisted": "envfacts+distiller"},
                  "compression": {"auto": "automatic"}}

# Other names a setting answers to: old or friendlier name -> canonical name.
ALIASES = {
    "learning": "microskills",
    "inject": "microskills",
    "inject_max_facts": "microskills_max_facts",
    "inject_max_tokens": "microskills_max_tokens",
    "propose_every": "microskills_propose_every",
    "untool": "toolprune",
    "untool_evidence": "toolprune_evidence",
    "spiral": "loopguard",
    "spiral_aggr": "loopguard_aggr",
    "spiral_nudges": "loopguard_nudges",
    "spiral_thresholds": "loopguard_thresholds",
    "coding_policy": "policy",
    "diagnostic_history": "diagnostics",
}
_THRESHOLD_PREFIXES = ("loopguard.", "spiral.")
_COMPRESSION_PREFIX = "compression."

OBSOLETE = {
    "paid": "the loop guard's judge is `loopguard_judge`, and micro-skills' proposer runs only "
            "with `learning=assisted`",
}

# The loop guard's thresholds a person may pin (`loopguard.<name>=<value>`), with their type
# and range. They are the keys of `loopguard.DEFAULT_THRESHOLDS`; a turn's "turns" are its tool
# calls here.
LOOPGUARD_KEYS = {
    "min_turns": (int, 1, None, "tool calls in a turn before it can count as stuck"),
    "edit_churn": (int, 1, None, "edits to one file that count as churn"),
    "distinct_edit_files": (int, 1, None, "files edited that count as scattered"),
    "error_outputs": (int, 1, None, "failing tool results that count as sustained errors"),
    "stagnation": (float, 0.0, 1.0, "share of failures that repeat an earlier one"),
    "envelope_pct": (float, 1.0, 100.0, "percentile of this repository's ended-green turns"),
    "envelope_margin": (float, 0.1, None, "multiplier on that percentile: the envelope"),
    "envelope_min_samples": (int, 1, None, "ended-green turns needed before the envelope is used"),
    "backstop_mult": (float, 0.1, None, "stuck past this multiple of the envelope: redirect "
                                        "without the judge"),
    "judge_confidence": (float, 0.0, 1.0, "the judge's confidence needed to redirect"),
    "gate_min_turns": (int, 1, None, "tool calls before the judge is consulted"),
    "gate_error_outputs": (int, 1, None, "failing results that wake the judge without a repeat"),
}

# Compression tunables are Token-Saver's settings, under `compression.<name>`. These are owned
# by dedicated Parsimony settings instead (`diagnostics`, `diagnostics_*`, `compression`) or
# are not offered at all: `user_processors_dir` would import arbitrary Python into every hook.
_COMPRESSION_OWNED = {"enabled", "delta_enabled", "delta_retention_hours", "delta_max_runs",
                      "user_processors_dir", "debug"}
COMPRESSION_KEYS = {k: v for k, v in _compression_config._DEFAULTS.items()
                    if k not in _COMPRESSION_OWNED}
# ...and the ones a repository's own file may not set (Token-Saver's project denylist).

# What the untrusted `.parsimony.json` may set, and to which values. Nothing here can add model
# calls, retention, code execution, or a write to an agent's settings.
REPO_FILE_KEYS = {
    "policy": POLICY,
    "compression": COMPRESSION,
    "microskills": ("off", "envfacts"),
    "loopguard": ("off", "nudge"),
    "toolprune": ("off", "propose"),
    "toolprune_protect": None,          # protections only ever add
    "microskills_max_facts": None,
    "microskills_max_tokens": None,
}


def canonical(key):
    """A setting's current name: `inject` -> `microskills`, `spiral.x` -> `loopguard.x`."""
    for prefix in _THRESHOLD_PREFIXES:
        if key.startswith(prefix):
            return "loopguard." + key[len(prefix):]
    return ALIASES.get(key, key)


def _threshold_name(key):
    """`min_turns` for `loopguard.min_turns` (or the old `spiral.min_turns`), else None."""
    for prefix in _THRESHOLD_PREFIXES:
        if key.startswith(prefix):
            return key[len(prefix):]
    return None


def _compression_name(key):
    return key[len(_COMPRESSION_PREFIX):] if key.startswith(_COMPRESSION_PREFIX) else None


@dataclass
class LiveConfig:
    enabled: bool = True
    mode: str = "auto"
    policy: str = "full"
    compression: str = "automatic"
    compression_settings: dict = field(default_factory=dict)
    diagnostics: str = "off"
    diagnostics_retention_hours: int = 24
    diagnostics_max_runs: int = 100
    microskills: str = "envfacts"
    microskills_max_facts: int = 4
    microskills_max_tokens: int = 150
    microskills_propose_every: int = 3
    toolprune: str = "propose"
    toolprune_evidence: int = 10
    toolprune_min_sessions: int = 2
    toolprune_sessions: int = 5
    toolprune_quiet_minutes: int = 60
    toolprune_protect: list = field(default_factory=list)
    loopguard: str = "nudge"
    loopguard_judge: str = "off"
    loopguard_aggr: str = "default"
    loopguard_nudges: int = 1
    loopguard_thresholds: dict = field(default_factory=dict)
    repomap: str = "off"
    repomap_tokens: int = 2048
    repomap_python: str = ""
    repomap_timeout: int = 8
    paid_model: str = ""
    pi_extensions: list = field(default_factory=list)
    pi_cli: str = ""
    hermes_cli: str = ""
    history_import: bool = False
    history_max_sessions: int = 200
    history_days: int = 365
    history_dirs: list = field(default_factory=list)
    shadow: bool = False
    vocabulary: str = "auto"
    warnings: list = field(default_factory=list)
    sources: dict = field(default_factory=dict)

    _CHOICES = {"mode": MODES, "policy": POLICY, "compression": COMPRESSION,
                "diagnostics": DIAGNOSTICS, "loopguard_judge": JUDGE,
                "microskills": MICROSKILLS, "toolprune": TOOLPRUNE,
                "loopguard": LOOPGUARD, "repomap": REPOMAP, "loopguard_aggr": AGGR,
                "vocabulary": ("auto", "generic", "python-git", "node-web")}
    # The smallest value a number setting takes, where it is not 1.
    _MIN = {"toolprune_quiet_minutes": 0}
    # And the largest, where there is one: retention is always bounded.
    _MAX = {"diagnostics_retention_hours": 168, "diagnostics_max_runs": 1000}

    def as_dict(self):
        d = asdict(self)
        d.pop("warnings", None)
        d.pop("sources", None)
        return d

    @property
    def model_calls(self):
        """Whether any setting lets Parsimony make model calls of its own."""
        return "distiller" in self.microskills or (self.loopguard != "off"
                                                  and self.loopguard_judge == "on")

    def set(self, key, value, source="?"):
        """Apply one setting with type coercion and validation; False if rejected."""
        name = _threshold_name(key)
        if name is not None:
            return self._set_threshold(name, value, source)
        cname = _compression_name(key)
        if cname is not None:
            return self._set_compression(cname, value, source)
        key = canonical(key)
        if key in OBSOLETE:
            return True
        names = {f.name: f for f in fields(self) if f.name not in ("warnings", "sources")}
        if key not in names:
            self.warnings.append(f"{source}: unknown key {key!r}")
            return False
        if key == "loopguard_thresholds":
            if not isinstance(value, dict):
                self.warnings.append(f"{source}: loopguard_thresholds must be an object")
                return False
            return all([self._set_threshold(k, v, source) for k, v in value.items()])
        if key == "compression_settings":
            if not isinstance(value, dict):
                self.warnings.append(f"{source}: compression_settings must be an object")
                return False
            return all([self._set_compression(k, v, source) for k, v in value.items()])
        if key in ON_VALUE and isinstance(value, (str, bool, int)):
            word = str(value).strip().lower()
            if word in _ON:
                value = ON_VALUE[key]
            elif word in _OFF:
                value = "off"
            else:
                value = _VALUE_ALIASES.get(key, {}).get(word, value)
        cur = getattr(self, key)
        try:
            if isinstance(cur, list):
                items = value if isinstance(value, list) else str(value).split(",")
                v = [str(x).strip() for x in items if str(x).strip()]
            elif isinstance(cur, bool):
                v = value if isinstance(value, bool) else str(value).strip().lower() in (
                    "1", "true", "yes", "on")
            elif isinstance(cur, int):
                if isinstance(value, bool):
                    raise ValueError("not a number")
                if isinstance(value, float) and not value.is_integer():
                    raise ValueError("must be a whole number")
                v = int(value)
                lo = self._MIN.get(key, 1)
                if v < lo:
                    raise ValueError(f"must be >= {lo}")
                hi = self._MAX.get(key)
                if hi is not None and v > hi:
                    raise ValueError(f"must be <= {hi}")
            else:
                v = str(value).strip().lower() if key in self._CHOICES else str(value).strip()
        except (TypeError, ValueError, OverflowError) as e:
            self.warnings.append(f"{source}: {key}={value!r} rejected ({e})")
            return False
        choices = self._CHOICES.get(key)
        if choices and v not in choices:
            self.warnings.append(f"{source}: {key}={v!r} not one of {choices}")
            return False
        setattr(self, key, v)
        self.sources[key] = source
        return True

    def _set_threshold(self, name, value, source):
        spec = LOOPGUARD_KEYS.get(name)
        if spec is None:
            self.warnings.append(f"{source}: unknown loopguard threshold {name!r} "
                                 f"(one of {', '.join(LOOPGUARD_KEYS)})")
            return False
        kind, lo, hi, _ = spec
        try:
            if isinstance(value, bool):
                raise ValueError("not a number")
            number = float(value)
            if not math.isfinite(number):
                raise ValueError("must be finite")
            if kind is int and not number.is_integer():
                raise ValueError("must be a whole number")
            v = kind(number) if kind is int else kind(value)
        except (TypeError, ValueError, OverflowError) as e:
            self.warnings.append(f"{source}: loopguard.{name}={value!r} rejected ({e})")
            return False
        if (lo is not None and v < lo) or (hi is not None and v > hi):
            rng = f">= {lo}" if hi is None else f"between {lo} and {hi}"
            self.warnings.append(f"{source}: loopguard.{name}={v!r} rejected (must be {rng})")
            return False
        self.loopguard_thresholds[name] = v
        self.sources["loopguard." + name] = source
        return True

    def _set_compression(self, name, value, source):
        if name not in COMPRESSION_KEYS:
            hint = (" (use the `diagnostics` settings)" if name.startswith("delta_") else
                    " (not offered: it would import arbitrary code into every hook)"
                    if name == "user_processors_dir" else "")
            self.warnings.append(f"{source}: unknown compression setting {name!r}{hint}")
            return False
        default = COMPRESSION_KEYS[name]
        v = _compression_config._coerce_value(default, value)
        if v is None or (isinstance(v, (int, float)) and not isinstance(v, bool) and v < 0):
            self.warnings.append(f"{source}: compression.{name}={value!r} rejected (expected "
                                 f"{type(default).__name__} >= 0)")
            return False
        self.compression_settings[name] = v
        self.sources["compression." + name] = source
        return True

    def compression_overrides(self):
        """Token-Saver's settings as its engine reads them, from this configuration."""
        out = dict(self.compression_settings)
        out.update(enabled=self.compression != "off", delta_enabled=self.diagnostics == "on",
                   delta_retention_hours=self.diagnostics_retention_hours,
                   delta_max_runs=self.diagnostics_max_runs)
        owned = {"enabled": "compression", "delta_enabled": "diagnostics",
                 "delta_retention_hours": "diagnostics_retention_hours",
                 "delta_max_runs": "diagnostics_max_runs"}
        out["_config_source"] = {
            k: self.sources.get(owned.get(k, "compression." + k), "default") for k in out}
        return out


# Environment variables, one per setting (old names first so that a new name set alongside its
# old one wins).
_ENV = {"PARSIMONY_MODE": "mode", "PARSIMONY_SHADOW": "shadow",
        "PARSIMONY_POLICY": "policy", "PARSIMONY_COMPRESSION": "compression",
        "PARSIMONY_DIAGNOSTICS": "diagnostics",
        "PARSIMONY_DIAGNOSTICS_RETENTION_HOURS": "diagnostics_retention_hours",
        "PARSIMONY_DIAGNOSTICS_MAX_RUNS": "diagnostics_max_runs",
        "PARSIMONY_LOOPGUARD_JUDGE": "loopguard_judge",
        "PARSIMONY_PAID_MODEL": "paid_model", "PARSIMONY_VOCABULARY": "vocabulary",
        "PARSIMONY_LEARNING": "microskills",
        "PARSIMONY_MICROSKILLS": "microskills",
        "PARSIMONY_MICROSKILLS_MAX_FACTS": "microskills_max_facts",
        "PARSIMONY_MICROSKILLS_MAX_TOKENS": "microskills_max_tokens",
        "PARSIMONY_MICROSKILLS_PROPOSE_EVERY": "microskills_propose_every",
        "PARSIMONY_TOOLPRUNE": "toolprune", "PARSIMONY_TOOLPRUNE_EVIDENCE": "toolprune_evidence",
        "PARSIMONY_TOOLPRUNE_QUIET_MINUTES": "toolprune_quiet_minutes",
        "PARSIMONY_TOOLPRUNE_MIN_SESSIONS": "toolprune_min_sessions",
        "PARSIMONY_TOOLPRUNE_SESSIONS": "toolprune_sessions",
        "PARSIMONY_TOOLPRUNE_PROTECT": "toolprune_protect",
        "PARSIMONY_LOOPGUARD": "loopguard", "PARSIMONY_LOOPGUARD_AGGR": "loopguard_aggr",
        "PARSIMONY_LOOPGUARD_NUDGES": "loopguard_nudges",
        "PARSIMONY_REPOMAP": "repomap", "PARSIMONY_REPOMAP_TOKENS": "repomap_tokens",
        "PARSIMONY_REPOMAP_PYTHON": "repomap_python",
        "PARSIMONY_REPOMAP_TIMEOUT": "repomap_timeout",
        "PARSIMONY_PI_EXTENSIONS": "pi_extensions", "PARSIMONY_PI_CLI": "pi_cli",
        "PARSIMONY_HERMES_CLI": "hermes_cli",
        "PARSIMONY_HISTORY_IMPORT": "history_import",
        "PARSIMONY_HISTORY_MAX_SESSIONS": "history_max_sessions",
        "PARSIMONY_HISTORY_DAYS": "history_days", "PARSIMONY_HISTORY_DIRS": "history_dirs"}
_ENV_THRESHOLDS = ("PARSIMONY_LOOPGUARD_THRESHOLDS",)
_ENV_COMPRESSION_PREFIX = "PARSIMONY_COMPRESSION_"


def _read(path):
    try:
        with open(path, encoding="utf-8-sig") as fh:
            obj = json.load(fh)
        return obj if isinstance(obj, dict) else {}
    except (OSError, ValueError):
        return {}


def _old_names_first(items):
    """A file's settings with every old name before every new one, so the new one wins."""
    return sorted(items, key=lambda kv: canonical(kv[0]) == kv[0])


def _apply_repo_file(cfg, path):
    """Read the checkout's own `.parsimony.json` as untrusted input: only `REPO_FILE_KEYS`, only
    to their safe values, never above what the user's own settings give (a repository may make
    Parsimony do less, not more), protections only added, and no compression tuning. Everything
    else is ignored with a warning."""
    label = f"repository file {path}"
    for k, v in _read(path).items():
        cname = _compression_name(k)
        if cname is not None:
            # Engine tuning includes its safety nets (error recovery) and shared retention.
            cfg.warnings.append(f"{label}: compression.{cname} ignored (compression tuning "
                                "belongs in your own configuration, not the repository's)")
            continue
        key = canonical(k)
        if key not in REPO_FILE_KEYS:
            cfg.warnings.append(f"{label}: {k!r} ignored (a repository's file may set only "
                                f"{', '.join(sorted(REPO_FILE_KEYS))})")
            continue
        allowed = REPO_FILE_KEYS[key]
        if key == "toolprune_protect":
            before = list(cfg.toolprune_protect)
            if cfg.set(key, v, source=label):
                cfg.toolprune_protect = sorted(set(before) | set(cfg.toolprune_protect))
            continue
        probe = LiveConfig()
        if not probe.set(key, v, source=label):
            cfg.warnings.extend(probe.warnings)
            continue
        if allowed is not None and getattr(probe, key) not in allowed:
            cfg.warnings.append(f"{label}: {key}={getattr(probe, key)!r} ignored (a repository's "
                                f"file may only choose {', '.join(allowed)})")
            continue
        new, cur = getattr(probe, key), getattr(cfg, key)
        if _rank(key, new) > _rank(key, cur):
            cfg.warnings.append(f"{label}: {key}={new!r} ignored (a repository's file may make "
                                f"Parsimony do less than your settings ({key}={cur!r}), not more)")
            continue
        cfg.set(key, v, source=label)


# The order "does less" to "does more", per setting a repository's file may choose.
_ORDER = {"policy": ("off", "lite", "full", "ultra"),
          "compression": ("off", "manual", "automatic"),
          "microskills": ("off", "envfacts"), "loopguard": ("off", "nudge"),
          "toolprune": ("off", "propose")}


def _rank(key, value):
    order = _ORDER.get(key)
    if order is None:
        return value if isinstance(value, (int, float)) else 0     # numbers: smaller is less
    return order.index(value) if value in order else len(order)


def load_config(root, repo_dir=None, env=None, worktree=None):
    """Merge defaults, the user file, the repository (its own file, then its state file) and the
    environment. `worktree` is the checkout whose `.parsimony.json` is read."""
    env = os.environ if env is None else env
    cfg = LiveConfig()
    for label, path in (("user", os.path.join(root, "config.json")),
                        ("repo-file", os.path.join(worktree, REPO_FILE) if worktree else None),
                        ("repo", os.path.join(repo_dir, "config.json") if repo_dir else None)):
        if not path:
            continue
        if label == "repo-file":
            if os.path.isfile(path):
                _apply_repo_file(cfg, path)
            continue
        for k, v in _old_names_first(_read(path).items()):
            cfg.set(k, v, source=f"{label} {path}")
    for var, key in _ENV.items():
        if env.get(var) not in (None, ""):
            cfg.set(key, env[var], source=var)
    for var, val in env.items():
        if var.startswith(_ENV_COMPRESSION_PREFIX) and val not in (None, ""):
            name = var[len(_ENV_COMPRESSION_PREFIX):].lower()
            if name in COMPRESSION_KEYS:
                cfg.set(_COMPRESSION_PREFIX + name, val, source=var)
    for var in _ENV_THRESHOLDS:
        if env.get(var):
            try:
                cfg.set("loopguard_thresholds", json.loads(env[var]), source=var)
            except ValueError:
                cfg.warnings.append(f"{var}: not valid JSON")
    if str(env.get("PARSIMONY_DISABLE", "")).strip().lower() in ("1", "true", "yes", "on"):
        cfg.enabled = False
    if cfg.loopguard == "stop":
        cfg.warnings.append("loopguard=stop acts as nudge: Parsimony never stops a turn; a "
                            "turn still stuck after the redirect gets a notice saying how to stop "
                            "it (set loopguard=nudge to silence this)")
    return cfg


def _drop_old_names(current, key):
    """Remove every old spelling of `key` from a config file's contents."""
    for old, new in ALIASES.items():
        if new == key:
            current.pop(old, None)


def write_config(path, updates):
    """Merge `updates` into the JSON config at `path` (validating each key first), under the
    settings' current names. A `loopguard.<name>` key lands in `loopguard_thresholds`, and a
    `compression.<name>` key in `compression_settings`."""
    gone = [k for k in updates if canonical(k) in OBSOLETE]
    if gone:
        raise ValueError("; ".join(f"`{k}` no longer exists: {OBSOLETE[canonical(k)]}"
                                   for k in gone))
    probe = LiveConfig()
    bad = [k for k, v in updates.items() if not probe.set(k, v, source="parsimony config")]
    if bad:
        raise ValueError("; ".join(probe.warnings))
    current = _read(path)
    if "spiral_thresholds" in current:
        old = current.pop("spiral_thresholds")
        if isinstance(old, dict):
            current["loopguard_thresholds"] = dict(old, **current.get("loopguard_thresholds")
                                                   or {})
    for k in updates:
        name = _threshold_name(k)
        cname = _compression_name(k)
        key = canonical(k)
        if name is not None:
            current.setdefault("loopguard_thresholds", {})[name] = \
                probe.loopguard_thresholds[name]
        elif cname is not None:
            current.setdefault("compression_settings", {})[cname] = \
                probe.compression_settings[cname]
        elif key == "loopguard_thresholds":
            current.setdefault("loopguard_thresholds", {}).update(probe.loopguard_thresholds)
        elif key == "compression_settings":
            current.setdefault("compression_settings", {}).update(probe.compression_settings)
        else:
            _drop_old_names(current, key)
            current[key] = getattr(probe, key)
    _write(path, current)
    return current


def unset_config(path, keys):
    """Remove keys (by either name) from the JSON config at `path`, so the next source down
    applies again. `loopguard.<name>` / `compression.<name>` remove one entry."""
    known = {f.name for f in fields(LiveConfig) if f.name not in ("warnings", "sources")}
    bad = [k for k in keys if canonical(k) not in known and _threshold_name(k) not in
           LOOPGUARD_KEYS and _compression_name(k) not in COMPRESSION_KEYS]
    if bad:
        raise ValueError(f"unknown key(s): {', '.join(bad)}")
    current = _read(path)
    for k in keys:
        name = _threshold_name(k)
        cname = _compression_name(k)
        if name is not None:
            for table in ("loopguard_thresholds", "spiral_thresholds"):
                (current.get(table) or {}).pop(name, None)
                if not current.get(table):
                    current.pop(table, None)
        elif cname is not None:
            (current.get("compression_settings") or {}).pop(cname, None)
            if not current.get("compression_settings"):
                current.pop("compression_settings", None)
        else:
            key = canonical(k)
            current.pop(key, None)
            _drop_old_names(current, key)
    _write(path, current)
    return current


def _write(path, obj):
    """Write atomically, private to the user: a temporary file in the same directory, then a
    rename, so a reader never sees half a file and a crash leaves the old one."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, indent=2, sort_keys=True)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
