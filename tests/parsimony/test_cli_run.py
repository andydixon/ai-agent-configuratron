"""`parsimony run` (compression for hosts whose hooks cannot replace output) and
`parsimony diagnostics`."""
import os
import subprocess
import sys


def parsimony(tmp_path, *args, **env):
    e = dict(os.environ, PARSIMONY_HOME=str(tmp_path / "home"), **env)
    e.pop("PARSIMONY_COMPRESSION", None)
    return subprocess.run([sys.executable, "-m", "parsimony", *args], cwd=tmp_path, env=e,
                          capture_output=True, text=True, timeout=60, check=False)


def test_run_keeps_the_exit_status_and_output(tmp_path):
    r = parsimony(tmp_path, "run", "--", "sh", "-c", "echo hello; exit 3")
    assert r.returncode == 3
    assert "hello" in r.stdout


def test_run_keeps_argument_quoting(tmp_path):
    r = parsimony(tmp_path, "run", "--", "printf", "%s|", "a b", "c")
    assert r.returncode == 0
    assert "a b|c|" in r.stdout


def test_run_without_a_command_is_a_usage_error(tmp_path):
    assert parsimony(tmp_path, "run").returncode == 2


def test_diagnostics_clear_works_on_an_empty_store(tmp_path):
    r = parsimony(tmp_path, "diagnostics", "clear")
    assert r.returncode == 0, r.stderr
    assert "Cleared 0" in r.stdout


def test_statusline_prints_one_line(tmp_path):
    r = subprocess.run([sys.executable, "-m", "parsimony", "--cwd", str(tmp_path), "statusline"],
                       input="{}", capture_output=True, text=True, timeout=60, check=False,
                       env=dict(os.environ, PARSIMONY_HOME=str(tmp_path / "home")))
    assert r.returncode == 0
    assert r.stdout.startswith("parsimony full") and r.stdout.count("\n") == 1
