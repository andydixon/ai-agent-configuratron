"""Fixtures for Parsimony's own tests: a git checkout, an isolated state root, and one hook
call through the real entry point (`runtime.hook.main`), with Parsimony's real defaults."""
import io
import json
import os

import pytest

from parsimony.runtime import hook


@pytest.fixture
def env(tmp_path):
    return {"PARSIMONY_HOME": str(tmp_path / "home"), "PARSIMONY_FOLD_SYNC": "1",
            "GIT_CEILING_DIRECTORIES": str(tmp_path), "PATH": os.environ.get("PATH", "")}


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    (r / ".git" / "info").mkdir(parents=True)
    (r / ".git" / "HEAD").write_text("ref: refs/heads/master\n")
    (r / ".git" / "config").write_text(
        '[remote "origin"]\n\turl = https://example.invalid/acme/widget.git\n')
    return str(r)


def call(env, payload, host="claude"):
    """One hook call; its final JSON answer."""
    out = io.StringIO()
    hook.main(["--host", host], io.StringIO(json.dumps(payload)), out, env)
    return json.loads(out.getvalue().splitlines()[-1])


def context(answer):
    """The model-facing context of an answer, whatever key the host uses."""
    hso = answer.get("hookSpecificOutput") or {}
    return hso.get("additionalContext") or answer.get("additionalContext") or ""


def start(env, repo, sid="s1", source="startup", host="claude"):
    return call(env, {"hook_event_name": "SessionStart", "session_id": sid, "source": source,
                      "cwd": repo}, host)


def prompt(env, repo, text, sid="s1", host="claude"):
    return call(env, {"hook_event_name": "UserPromptSubmit", "session_id": sid, "cwd": repo,
                      "prompt": text, "prompt_id": "p-" + text[:8]}, host)
