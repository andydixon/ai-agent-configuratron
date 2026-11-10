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


def test_benchmark_corpus_and_dry_run(tmp_path):
    assert parsimony(tmp_path, "benchmark", "--corpus", "--json").returncode == 0
    marker = tmp_path / "ran"
    r = parsimony(tmp_path, "benchmark", "--dry-run", "--", "touch", str(marker))
    assert r.returncode == 0, r.stderr
    assert not marker.exists()                       # --dry-run is honoured, not run


def test_loops_and_stats_survive_damaged_state(tmp_path):
    for cmd in ("loops", "stats"):
        assert parsimony(tmp_path, "--host", "claude", cmd).returncode == 0
    for f in (tmp_path / "home").rglob("*"):
        if f.is_dir() and f.name == "claude":
            (f / "events.jsonl").write_text('5\n{"kind":"nudge","at":"x"}\n'
                                             '{"kind":"inject","chars":"12"}\n')
            (f / "ledger.jsonl").write_text('[1]\n')
    for cmd in ("loops", "stats"):
        r = parsimony(tmp_path, "--host", "claude", cmd)
        assert r.returncode == 0, r.stderr
