"""`parsimony install` / `uninstall`: plans first, rule files that never touch text that is not
Parsimony's, and no agent command without `--yes`."""
import argparse
import os

import pytest

from parsimony.policy import rules
from parsimony.runtime import install


def args(tmp_path, cmd="install", **kw):
    return argparse.Namespace(cmd=cmd, cwd=str(tmp_path), agent=kw.get("agent"),
                              rules=kw.get("rules"), yes=kw.get("yes", False),
                              purge=kw.get("purge", False))


def test_merge_keeps_text_outside_the_section():
    mine = "# Rules\n\nUse tabs.\n"
    once = rules.merge(mine, "full", "0")
    assert once.startswith(mine.rstrip("\n")) and rules.BEGIN in once and rules.END in once
    assert rules.merge(once, "full", "0") == once                 # idempotent
    assert "level: ultra" in rules.merge(once, "ultra", "0")      # replaced, not appended
    assert rules.merge(once, "ultra", "0").count(rules.BEGIN) == 1
    assert rules.merge(once, "off", "0") == mine                  # removed cleanly


def test_a_plan_changes_nothing(tmp_path, monkeypatch):
    ran = []
    monkeypatch.setattr(install.subprocess, "run", lambda *a, **k: ran.append(a))
    assert install.run(args(tmp_path, agent=["claude"], rules=["cursor"]), "full",
                       str(tmp_path / "state")) == 0
    assert not ran and not (tmp_path / ".cursor").exists()


def test_yes_runs_the_agents_own_commands(tmp_path, monkeypatch):
    ran = []

    def fake(cmd, check):
        ran.append(cmd)
        return argparse.Namespace(returncode=0)
    monkeypatch.setattr(install.subprocess, "run", fake)
    assert install.run(args(tmp_path, agent=["codex"], yes=True), "full", "x") == 0
    assert ran[0][:4] == ["codex", "plugin", "marketplace", "add"]
    assert ran[1] == ["codex", "plugin", "add", "parsimony@parsimony"]


def test_a_foreign_rule_file_is_refused(tmp_path):
    p = tmp_path / ".windsurf" / "rules" / "parsimony.md"
    p.parent.mkdir(parents=True)
    p.write_text("someone else's\n")
    assert install.run(args(tmp_path, rules=["windsurf"], yes=True), "full", "x") == 1
    assert p.read_text() == "someone else's\n"


def test_install_then_uninstall_round_trips(tmp_path):
    (tmp_path / "AGENTS.md").write_text("# Mine\n")
    assert install.run(args(tmp_path, rules=["agents", "kiro"], yes=True), "lite", "x") == 0
    assert "level: lite" in (tmp_path / ".kiro" / "steering" / "parsimony.md").read_text()
    assert install.run(args(tmp_path, "uninstall", rules=["agents", "kiro"], yes=True),
                       "lite", "x") == 0
    assert (tmp_path / "AGENTS.md").read_text() == "# Mine\n"
    assert not (tmp_path / ".kiro" / "steering" / "parsimony.md").exists()


def test_purge_only_when_asked(tmp_path):
    state = tmp_path / "state"
    state.mkdir()
    install.run(args(tmp_path, "uninstall", rules=["cline"], yes=True), "full", str(state))
    assert state.exists()
    install.run(args(tmp_path, "uninstall", rules=["cline"], yes=True, purge=True), "full",
                str(state))
    assert not state.exists()


@pytest.mark.parametrize("agent", ["pi", "opencode", "hermes", "cursor", "antigravity"])
def test_agents_without_a_plugin_command_get_instructions(tmp_path, agent, capsys):
    install.run(args(tmp_path, agent=[agent]), "full", "x")
    assert "run yourself:" in capsys.readouterr().out


def test_malformed_markers_are_refused_not_guessed():
    for text in (f"{rules.BEGIN}\nmine\n", f"mine\n{rules.END}\n",
                 f"{rules.END}\n{rules.BEGIN}\n", f"{rules.BEGIN}{rules.END}{rules.BEGIN}{rules.END}"):
        with pytest.raises(ValueError):
            rules.merge(text, "full", "0")


@pytest.mark.parametrize("planted", ["AGENTS.md", ".cursor"])
def test_symbolic_links_in_a_project_are_refused(tmp_path, planted):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret").write_text("token\n")
    project = tmp_path / "project"
    project.mkdir()
    target = outside / "secret" if planted == "AGENTS.md" else outside
    os.symlink(target, project / planted)
    tool = "agents" if planted == "AGENTS.md" else "cursor"
    assert install.run(args(project, rules=[tool], yes=True), "full", "x") == 1
    assert (outside / "secret").read_text() == "token\n"
    assert sorted(os.listdir(outside)) == ["secret"]


def test_a_planted_temporary_file_link_is_not_followed(tmp_path):
    victim = tmp_path / "victim"
    victim.write_text("keep\n")
    project = tmp_path / "project"
    project.mkdir()
    os.symlink(victim, project / "AGENTS.md.parsimony-tmp")
    assert install.run(args(project, rules=["agents"], yes=True), "full", "x") == 0
    assert victim.read_text() == "keep\n"
    assert rules.BEGIN in (project / "AGENTS.md").read_text()
