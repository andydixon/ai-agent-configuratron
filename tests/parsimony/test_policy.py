"""The coding policy: `full` by default, one start block, session switches, persistence."""
import json
import os

from parsimony import policy
from parsimony.runtime.config import LiveConfig, load_config

from .conftest import call, context, prompt, start


def test_full_is_the_default_everywhere():
    assert LiveConfig().policy == "full" == policy.DEFAULT_MODE
    assert load_config("/nonexistent", env={}).policy == "full"


def test_each_level_keeps_only_its_own_row_of_the_level_table():
    full = policy.render("full")
    assert full.startswith("PARSIMONY POLICY ACTIVE (level: full)")
    assert "| **full** |" in full and "| **ultra** |" not in full and "| **lite** |" not in full
    ultra = policy.render("ultra")
    assert "| **ultra** |" in ultra and "| **full** |" not in ultra
    # the rules that must never be cut are in every level
    for level in ("lite", "full", "ultra"):
        assert "Never cut: validation at trust boundaries" in policy.render(level)
    assert policy.render("off") == ""


def test_session_start_injects_the_policy_once_as_one_block(env, repo):
    out = start(env, repo)
    text = context(out)
    assert text.count("PARSIMONY POLICY ACTIVE (level: full)") == 1
    # a resumed Claude Code conversation already carries it: nothing is added twice
    assert context(start(env, repo, source="resume")) == ""


def test_learned_facts_and_the_policy_share_one_block(env, repo):
    from parsimony.runtime.paths import repo_identity, repo_state_dir
    from parsimony.runtime.store import Store
    st = Store(repo_state_dir(repo_identity(repo, env), "claude", env))
    st.write("injection.json", {"rendered": "# facts\n- `make test` runs the suite here.\n"})
    out = start(env, repo)
    text = context(out)
    assert text.index("PARSIMONY POLICY ACTIVE") < text.index("`make test` runs the suite")
    assert "learned fact(s)" in out.get("systemMessage", "")


def test_a_session_switch_lasts_for_that_session_only(env, repo):
    start(env, repo, sid="a")
    out = prompt(env, repo, "/parsimony:mode ultra", sid="a")
    assert "PARSIMONY POLICY CHANGED (level: ultra)" in context(out)
    assert "| **ultra** |" in context(out)
    # a compaction re-renders the session's own level
    assert "(level: ultra)" in context(start(env, repo, sid="a", source="compact"))
    # a new session starts at the configured level again
    assert "(level: full)" in context(start(env, repo, sid="b"))
    # and nothing was persisted
    assert not os.path.exists(os.path.join(env["PARSIMONY_HOME"], "config.json"))


def test_a_default_switch_is_persisted_for_the_user(env, repo):
    start(env, repo)
    out = prompt(env, repo, "/parsimony:mode default lite")
    assert "also your default" in context(out)
    with open(os.path.join(env["PARSIMONY_HOME"], "config.json")) as fh:
        assert json.load(fh)["policy"] == "lite"
    assert "(level: lite)" in context(start(env, repo, sid="new"))


def test_codex_and_pi_spellings_switch_too():
    assert policy.parse_command("$parsimony:mode lite") == ("set", "lite")
    assert policy.parse_command("/parsimony mode ULTRA") == ("set", "ultra")
    assert policy.parse_command("/parsimony:mode") == ("show", None)
    assert policy.parse_command("/parsimony:mode extreme")[0] == "invalid"


def test_off_only_as_a_whole_message(env, repo):
    assert policy.parse_command("stop parsimony") == ("set", "off")
    assert policy.parse_command("Normal mode.") == ("set", "off")
    assert policy.parse_command("please add a normal mode toggle") is None
    start(env, repo)
    assert "POLICY OFF" in context(prompt(env, repo, "stop parsimony"))
    assert context(start(env, repo, source="compact")) == ""


def test_policy_off_leaves_the_other_mechanisms_alone(env, repo):
    env = dict(env, PARSIMONY_POLICY="off")
    assert context(start(env, repo)) == ""
    cfg = load_config(env["PARSIMONY_HOME"], env=env)
    assert (cfg.loopguard, cfg.microskills, cfg.compression) == ("nudge", "envfacts", "automatic")


def test_an_invalid_level_names_the_valid_ones(env, repo):
    start(env, repo)
    text = context(prompt(env, repo, "/parsimony:mode extreme"))
    assert "did not change" in text and "lite, full, ultra" in text


def test_ordinary_prompts_add_nothing(env, repo):
    start(env, repo)
    assert context(prompt(env, repo, "fix the failing test")) == ""


def test_a_subagent_gets_the_policy(env, repo):
    start(env, repo)
    prompt(env, repo, "/parsimony:mode lite")
    out = call(env, {"hook_event_name": "SubagentStart", "session_id": "s1", "cwd": repo,
                     "agent_id": "sub-1", "agent_type": "Explore"})
    assert out["hookSpecificOutput"]["hookEventName"] == "SubagentStart"
    assert "(level: lite)" in context(out)
