"""Compression of a finished command's output in Claude Code's PostToolUse hook."""
import copy

import pytest

from parsimony.runtime import hook

from .conftest import call

STAT = "\n".join(f" src/file{i}.py | {i % 9 + 1} +++--" for i in range(400))
PYTEST = "\n".join(
    ["============================= test session starts =============================="]
    + [f"tests/test_mod.py::test_case_{i} PASSED" for i in range(300)]
    + ["tests/test_mod.py::test_broken FAILED",
       "=================================== FAILURES ===================================",
       "_________________________________ test_broken __________________________________",
       "    def test_broken():",
       ">       assert compute() == 3",
       "E       assert 2 == 3",
       "tests/test_mod.py:12: AssertionError",
       "=========================== short test summary info ============================",
       "FAILED tests/test_mod.py::test_broken - assert 2 == 3",
       "======================== 1 failed, 300 passed in 1.23s ========================="])


@pytest.fixture(autouse=True)
def _isolated(env, monkeypatch):
    # The engine's own stores (savings, audit log) resolve the state root from the process.
    monkeypatch.setenv("PARSIMONY_HOME", env["PARSIMONY_HOME"])


def bash(repo, command, stdout, event="PostToolUse", **resp):
    p = {"hook_event_name": event, "session_id": "s1", "cwd": repo, "tool_name": "Bash",
         "tool_use_id": "t1", "tool_input": {"command": command}}
    if event == "PostToolUseFailure":
        p["error"] = "Exit code 1\n" + stdout
    else:
        p["tool_response"] = dict({"stdout": stdout, "stderr": "", "interrupted": False,
                                   "isImage": False}, **resp)
    return p


def replaced(answer):
    return (answer.get("hookSpecificOutput") or {}).get("updatedToolOutput")


def test_large_output_is_replaced_keeping_its_shape(env, repo):
    out = replaced(call(env, bash(repo, "git diff --stat", STAT)))
    assert out is not None
    assert set(out) == {"stdout", "stderr", "interrupted", "isImage"}
    assert out["stderr"] == "" and out["interrupted"] is False
    assert len(out["stdout"]) < len(STAT) / 2
    assert "PARSIMONY_RAW=1" in out["stdout"]


def test_a_failing_test_survives_compression(env, repo):
    out = replaced(call(env, bash(repo, "pytest -v", PYTEST)))
    assert out is not None
    assert "test_broken" in out["stdout"]
    assert "assert 2 == 3" in out["stdout"]


@pytest.mark.parametrize("command", [
    "PARSIMONY_RAW=1 git diff --stat",       # the agent asked for everything
    "git diff --stat && git status",         # a chain cannot be split after the fact
    "sudo git diff --stat",                  # refused by the eligibility policy
])
def test_commands_left_alone(env, repo, command):
    assert replaced(call(env, bash(repo, command, STAT))) is None


@pytest.mark.parametrize("resp", [{"interrupted": True}, {"backgroundTaskId": "b1"},
                                  {"isImage": True}])
def test_unfinished_or_non_text_results_left_alone(env, repo, resp):
    assert replaced(call(env, bash(repo, "git diff --stat", STAT, **resp))) is None


def test_small_saving_left_alone(env, repo):
    assert replaced(call(env, bash(repo, "git diff --stat", STAT[:300]))) is None


def test_failure_is_never_compressed(env, repo):
    assert replaced(call(env, bash(repo, "git diff --stat", STAT,
                                   event="PostToolUseFailure"))) is None


@pytest.mark.parametrize("value", ["manual", "off"])
def test_only_automatic_compresses(env, repo, value):
    env["PARSIMONY_COMPRESSION"] = value
    assert replaced(call(env, bash(repo, "git diff --stat", STAT))) is None


def test_hosts_without_output_replacement_get_none(env, repo):
    p = bash(repo, "git diff --stat", STAT)
    assert replaced(call(env, p, host="codex")) is None


def test_controller_sees_the_original_output(env, repo, monkeypatch):
    seen = []
    from parsimony.runtime import controller
    real = controller.LiveController.handle

    def spy(self):
        seen.append(copy.deepcopy(self.p.get("tool_response")))
        return real(self)
    monkeypatch.setattr(controller.LiveController, "handle", spy)
    p = bash(repo, "git diff --stat", STAT)
    answer = hook.run(p, env, host_hint="claude")
    assert replaced(answer) is not None
    assert seen and seen[0]["stdout"] == STAT
    assert p["tool_response"]["stdout"] == STAT      # the payload itself is not changed


def test_a_compression_error_keeps_the_rest_of_the_answer(env, repo, monkeypatch):
    from parsimony.compression import posthoc

    def boom(*a, **k):
        raise RuntimeError("boom")
    monkeypatch.setattr(posthoc, "compress_finished", boom)
    assert replaced(call(env, bash(repo, "git diff --stat", STAT))) is None


def test_a_pipeline_whose_status_hides_the_command_is_not_treated_as_passing(env, repo,
                                                                            monkeypatch):
    from parsimony.compression import posthoc
    seen = []
    real = posthoc.compress_finished

    def spy(command, output, **kw):
        seen.append(kw["exit_code"])
        return real(command, output, **kw)
    monkeypatch.setattr(posthoc, "compress_finished", spy)
    call(env, bash(repo, "pytest -v", PYTEST))
    call(env, bash(repo, "pytest -v 2>&1 | tail -n 400", PYTEST))
    assert seen == [0, None]
