# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
# Modified for Parsimony: adapted from Token-Saver (Apache-2.0) tests/test_cli.py; see docs/SOURCES_AND_LICENCES.md.

"""Tests for the token-saver CLI subcommands."""

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import parsimony.compression as src

IS_WINDOWS = os.name == "nt"

REPO_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _run_cli(*args, stdin=None):
    """Run the CLI and return its status, stdout, and stderr."""
    result = subprocess.run(  # noqa: S603
        [sys.executable, "-m", "parsimony.compression.cli", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=REPO_DIR,
        input=stdin,
        check=False,
    )
    return result.returncode, result.stdout, result.stderr




class TestStatsCommand:
    def test_stats_human_readable(self, tmp_path, monkeypatch):
        monkeypatch.setenv("PARSIMONY_COMPRESSION_DB_DIR", str(tmp_path))
        rc, stdout, _ = _run_cli("stats")
        assert rc == 0
        assert "Parsimony compression savings" in stdout

    def test_stats_json(self, tmp_path, monkeypatch):
        monkeypatch.setenv("PARSIMONY_COMPRESSION_DB_DIR", str(tmp_path))
        rc, stdout, _ = _run_cli("stats", "--json")
        assert rc == 0
        data = json.loads(stdout)
        assert "session" in data
        assert "lifetime" in data

    def test_stats_callback_preserves_host_arguments_during_render(
        self, monkeypatch
    ):
        from parsimony.compression import cli
        from parsimony.compression import stats

        original_argv = ["host-app", "--unrelated-option"]
        monkeypatch.setattr(sys, "argv", original_argv)
        received = []

        def render(arguments):
            assert sys.argv is original_argv
            received.append(arguments)

        monkeypatch.setattr(stats, "main", render)
        cli.cmd_stats(argparse.Namespace(json=True))
        cli.cmd_stats(argparse.Namespace(json=False))
        assert received == [["--json"], []]
        assert original_argv == ["host-app", "--unrelated-option"]


class TestNoCommand:
    def test_no_args_shows_help(self):
        rc, stdout, _ = _run_cli()
        assert rc == 0
        assert "token-saver" in stdout.lower() or "usage" in stdout.lower()


class TestBenchmarkCommand:
    def test_benchmark_dry_run(self):
        rc, stdout, _ = _run_cli("benchmark", "git diff HEAD", "--dry-run")
        assert rc == 0
        assert "Processor:" in stdout
        assert "git" in stdout

    def test_benchmark_dry_run_json(self):
        rc, stdout, _ = _run_cli(
            "benchmark", "git diff HEAD", "--dry-run", "--format", "json"
        )
        assert rc == 0
        data = json.loads(stdout)
        assert data["dry_run"] is True
        assert data["processor"] == "git"
        assert data["command"] == "git diff HEAD"

    def test_benchmark_real_command(self):
        rc, stdout, _ = _run_cli("benchmark", "echo hello")
        assert rc == 0
        assert "Parsimony compression benchmark" in stdout
        assert "Original:" in stdout
        assert "Compressed:" in stdout

    def test_benchmark_json_format(self):
        rc, stdout, _ = _run_cli("benchmark", "echo hello", "--format", "json")
        assert rc == 0
        data = json.loads(stdout)
        assert "original_chars" in data
        assert "compressed_chars" in data
        assert "processor" in data
        assert "savings_percent" in data

    def test_benchmark_show_removed_text(self):
        rc, stdout, _ = _run_cli(
            "benchmark", "git log --oneline -50", "--show-removed"
        )
        assert rc == 0
        assert "Removed breakdown:" in stdout
        assert "Lines:" in stdout

    def test_benchmark_show_removed_json(self):
        rc, stdout, _ = _run_cli(
            "benchmark",
            "git log --oneline -50",
            "--show-removed",
            "--format",
            "json",
        )
        assert rc == 0
        data = json.loads(stdout)
        assert "removed" in data
        assert "lines_removed" in data["removed"]
        assert "chars_removed" in data["removed"]

    def test_benchmark_no_show_removed_omits_key(self):
        rc, stdout, _ = _run_cli("benchmark", "echo hello", "--format", "json")
        assert rc == 0
        data = json.loads(stdout)
        assert "removed" not in data

    def test_benchmark_stdin_compresses_piped_output(self):
        piped = (
            "\n".join(f"{i:07x} commit message {i}" for i in range(50)) + "\n"
        )
        rc, stdout, _ = _run_cli(
            "benchmark",
            "git log --oneline",
            "--stdin",
            "--format",
            "json",
            stdin=piped,
        )
        assert rc == 0
        data = json.loads(stdout)
        assert data["processor"] == "git"
        assert data["original_chars"] == len(piped)
        assert data["compressed_chars"] < data["original_chars"]

    def test_benchmark_stdin_does_not_execute(self):
        # Command would fail if executed, but --stdin must not run it.
        rc, stdout, _ = _run_cli(
            "benchmark",
            "git log --oneline",
            "--stdin",
            "--format",
            "json",
            stdin="hello world\n",
        )
        assert rc == 0
        data = json.loads(stdout)
        assert data["original_chars"] == len("hello world\n")


class TestDiffstat:
    def test_summarize_removed_lines(self):
        from parsimony.compression import diffstat

        original = "a\nb\nc\nd\ne\n"
        compressed = "a\ne\n"
        s = src.diffstat.summarize(original, compressed)
        assert s["original_lines"] == 5
        assert s["compressed_lines"] == 2
        assert s["lines_removed"] == 3
        assert s["chars_removed"] == len(original) - len(compressed)
        assert "b" in s["removed_samples"]

    def test_summarize_added_summary_line(self):
        from parsimony.compression import diffstat

        original = "x\ny\nz\n"
        compressed = "x\n... (2 more)\n"
        s = src.diffstat.summarize(original, compressed)
        assert s["lines_added"] >= 1
        assert any("more" in a for a in s["added_samples"])

    def test_summarize_no_change(self):
        from parsimony.compression import diffstat

        s = src.diffstat.summarize("same\n", "same\n")
        assert s["lines_removed"] == 0
        assert s["lines_added"] == 0
        assert s["chars_removed"] == 0

    def test_format_summary_contains_sections(self):
        from parsimony.compression import diffstat

        text = src.diffstat.format_summary(
            src.diffstat.summarize("a\nb\nc\n", "a\n")
        )
        assert "Removed breakdown:" in text
        assert "Lines:" in text
        assert "Chars:" in text






def test_explain_and_core_work_without_host_adapter_package(tmp_path):
    runtime = tmp_path / "runtime"
    shutil.copytree(
        pathlib.Path(REPO_DIR) / "parsimony",
        runtime / "parsimony",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    profile = tmp_path / "profile"
    profile.mkdir()
    environment = dict(os.environ)
    for name in tuple(environment):
        if name.startswith("PARSIMONY_COMPRESSION_"):
            environment.pop(name)
    environment.update(
        HOME=str(profile),
        USERPROFILE=str(profile),
        APPDATA=str(profile),
        PARSIMONY_COMPRESSION_DB_DIR=str(profile),
    )
    program = """
import argparse
import pathlib
import sys
sys.path.insert(0, sys.argv[1])
from parsimony.compression import cli
from parsimony.compression import core
loaded_root = pathlib.Path(cli.__file__).resolve().parent.parent.parent
assert loaded_root == pathlib.Path(sys.argv[1]).resolve()
assert core.should_compress("git status")
assert not core.should_compress("sudo git status")
cli.cmd_explain(argparse.Namespace(command_str="git status", format="json"))
assert "scripts.hook_pretool" not in sys.modules
"""
    result = subprocess.run(  # noqa: S603 — fixed isolated runtime probe.
        [sys.executable, "-I", "-c", program, str(runtime)],
        cwd=profile,
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=20,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    decision = json.loads(result.stdout)
    assert decision["compressible"] is True
    assert decision["processor"] == "git"
    assert list(profile.iterdir()) == []
