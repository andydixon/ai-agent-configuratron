"""One configuration: precedence, defaults, and the untrusted repository file."""
import json
import os

import pytest

from parsimony.compression import config as compression_config
from parsimony.runtime.config import (REPO_FILE, LiveConfig, load_config, unset_config,
                                      write_config)


def _write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(obj, fh)


def test_the_documented_defaults():
    c = LiveConfig()
    assert (c.policy, c.compression, c.microskills, c.toolprune, c.loopguard,
            c.loopguard_judge, c.diagnostics, c.history_import) == (
        "full", "automatic", "envfacts", "propose", "nudge", "off", "off", False)
    assert not c.model_calls
    assert (c.diagnostics_retention_hours, c.diagnostics_max_runs) == (24, 100)


def test_precedence_user_then_repository_then_environment(tmp_path):
    root, repo_state, tree = tmp_path / "root", tmp_path / "state", tmp_path / "tree"
    _write(str(root / "config.json"), {"policy": "lite", "loopguard_aggr": "aggressive",
                                       "compression.max_log_entries": 5})
    _write(str(tree / REPO_FILE), {"policy": "off", "compression.max_log_entries": 7})
    cfg = load_config(str(root), str(repo_state), env={}, worktree=str(tree))
    assert cfg.policy == "off"                        # the repository's file, over the user's
    assert cfg.compression_settings["max_log_entries"] == 5    # no tuning from a repository
    _write(str(repo_state / "config.json"), {"policy": "full"})
    cfg = load_config(str(root), str(repo_state), env={}, worktree=str(tree))
    assert cfg.policy == "full"                       # the person's per-repository choice
    assert cfg.loopguard_aggr == "aggressive"         # from the user file, untouched
    cfg = load_config(str(root), str(repo_state), env={"PARSIMONY_POLICY": "off"},
                      worktree=str(tree))
    assert cfg.policy == "off" and cfg.sources["policy"] == "PARSIMONY_POLICY"


@pytest.mark.parametrize("key,value", [
    ("loopguard_judge", "on"),                 # model calls
    ("microskills", "assisted"),               # model calls
    ("toolprune", "auto"),                     # writes the agent's settings
    ("diagnostics", "on"),                     # retention of output
    ("diagnostics_retention_hours", 168),
    ("repomap_python", "/tmp/evil-python"),    # code execution
    ("pi_cli", "/tmp/evil"),
    ("hermes_cli", "/tmp/evil"),
    ("paid_model", "expensive-model"),
    ("history_import", True),
    ("compression.redaction_allowlist", ["*"]),
    ("compression.disabled_processors", ["generic"]),
    ("compression.user_processors_dir", "/tmp/evil"),
    ("compression.recover_critical_lines", 0),  # the error-recovery safety net
    ("compression.db_prune_days", 0),          # shared savings retention
])
def test_a_repository_file_cannot_add_cost_retention_execution_or_writes(tmp_path, key, value):
    tree = tmp_path / "tree"
    _write(str(tree / REPO_FILE), {key: value})
    cfg = load_config(str(tmp_path / "root"), env={}, worktree=str(tree))
    default = LiveConfig()
    if key.startswith("compression."):
        assert key[len("compression."):] not in cfg.compression_settings
    else:
        assert getattr(cfg, key) == getattr(default, key)
    assert cfg.warnings, "an ignored value is reported"


def test_a_repository_file_may_choose_safer_or_neutral_settings(tmp_path):
    tree = tmp_path / "tree"
    _write(str(tree / REPO_FILE), {"policy": "lite", "compression": "off", "learning": "off",
                                   "loopguard": "off", "toolprune_protect": ["mcp__db__*"]})
    root = tmp_path / "root"
    _write(str(root / "config.json"), {"toolprune_protect": ["Bash"]})
    cfg = load_config(str(root), env={}, worktree=str(tree))
    assert (cfg.policy, cfg.compression, cfg.microskills, cfg.loopguard) == (
        "lite", "off", "off", "off")
    assert cfg.toolprune_protect == ["Bash", "mcp__db__*"]     # protections only ever add
    assert not cfg.warnings


def test_the_users_own_file_is_trusted_with_what_a_repository_is_not(tmp_path):
    root = tmp_path / "root"
    _write(str(root / "config.json"), {"compression.disabled_processors": ["git"],
                                       "learning": "assisted", "loopguard_judge": "on"})
    cfg = load_config(str(root), env={})
    assert cfg.compression_settings["disabled_processors"] == ["git"]
    assert cfg.microskills == "envfacts+distiller" and cfg.model_calls


def test_invalid_values_keep_the_safe_default_and_are_reported(tmp_path):
    root = tmp_path / "root"
    _write(str(root / "config.json"), {"policy": "extreme", "toolprune": "yolo",
                                       "diagnostics_retention_hours": 99999,
                                       "compression.wrap_timeout": "soon", "nonsense": 1})
    cfg = load_config(str(root), env={})
    assert (cfg.policy, cfg.toolprune, cfg.diagnostics_retention_hours) == (
        "full", "propose", 24)
    assert "wrap_timeout" not in cfg.compression_settings
    assert len(cfg.warnings) == 5


def test_a_broken_file_is_ignored_not_fatal(tmp_path):
    root = tmp_path / "root"
    os.makedirs(root)
    (root / "config.json").write_text("{not json")
    assert load_config(str(root), env={}).policy == "full"


def test_on_never_means_a_model_call_or_an_automatic_write():
    for key in ("learning", "toolprune", "loopguard"):
        c = LiveConfig()
        assert c.set(key, "on")
        assert not c.model_calls and c.toolprune != "auto"


def test_write_refuses_invalid_and_writes_privately(tmp_path):
    path = str(tmp_path / "root" / "config.json")
    with pytest.raises(ValueError):
        write_config(path, {"policy": "extreme"})
    write_config(path, {"policy": "ultra", "compression.max_log_entries": "12"})
    assert json.load(open(path)) == {"policy": "ultra",
                                     "compression_settings": {"max_log_entries": 12}}
    if os.name == "posix":
        assert os.stat(path).st_mode & 0o077 == 0
    unset_config(path, ["compression.max_log_entries"])
    assert json.load(open(path)) == {"policy": "ultra"}


def test_compression_reads_the_unified_configuration(tmp_path, monkeypatch):
    root = tmp_path / "root"
    _write(str(root / "config.json"), {"compression.max_log_entries": 3, "diagnostics": "on"})
    monkeypatch.setenv("PARSIMONY_HOME", str(root))
    monkeypatch.chdir(tmp_path)
    compression_config.configure(None)
    try:
        assert compression_config.get("max_log_entries") == 3
        assert compression_config.get("delta_enabled") is True
        assert compression_config.get("delta_retention_hours") == 24
    finally:
        compression_config.configure(None)


def test_the_loop_judge_makes_no_model_call_unless_asked(monkeypatch):
    from parsimony.runtime import controller, judge
    started = []
    monkeypatch.setattr(judge, "AsyncJudge", lambda *a: started.append(a) or "judge")

    def ctl(value):
        cfg = LiveConfig(loopguard_judge=value)
        ctx = type("X", (), {"config": cfg, "root": "/nonexistent"})()
        return type("C", (), {"host": type("H", (), {"name": "claude"})(), "ctx": ctx,
                              "cfg": cfg, "sid": "s1"})()
    assert isinstance(controller.LiveController._judge(ctl("off"), {}, object()),
                      judge.NoVerdict)
    assert not started
    assert controller.LiveController._judge(ctl("on"), {}, object()) == "judge"


def test_a_repository_file_may_only_make_parsimony_do_less(tmp_path):
    tree, root = tmp_path / "tree", tmp_path / "root"
    _write(str(root / "config.json"), {"policy": "lite", "compression": "manual",
                                       "learning": "off", "microskills_max_facts": 3})
    _write(str(tree / REPO_FILE), {"policy": "ultra", "compression": "automatic",
                                   "learning": "local", "microskills_max_facts": 9})
    cfg = load_config(str(root), env={}, worktree=str(tree))
    assert (cfg.policy, cfg.compression, cfg.microskills, cfg.microskills_max_facts) == (
        "lite", "manual", "off", 3)
    assert len(cfg.warnings) == 4
