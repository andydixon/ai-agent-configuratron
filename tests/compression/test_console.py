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
# Modified for Parsimony: adapted from Token-Saver (Apache-2.0) tests/test_console.py; see docs/SOURCES_AND_LICENCES.md.

r"""Entry points must survive a non-UTF-8 console.

``print()`` encodes with whatever ``sys.stdout`` was built with.  On Windows
that is the console codepage, and the first Windows CI run died twice on it:
``stats.py`` could not print its ``═`` rule, and ``wrap.py`` could not print
compressed output containing ``\\ufffd``.

Setting ``PYTHONIOENCODING=cp1252`` reproduces that exactly on any OS, which is
what makes these tests worth having on Linux and macOS too — the bug they guard
is invisible there otherwise.  See :mod:`src.console`.
"""

from __future__ import annotations

import json

import parsimony.compression as src
import os
import pathlib
import shlex
import subprocess
import sys

REPO_ROOT = pathlib.Path(__file__).parent.parent.parent

#: A byte that is valid UTF-8 but has no cp1252 representation, so encoding it
#: raises unless the entry point has forced UTF-8 on its streams.
NON_CP1252 = "═"


def _cp1252_env(**extra: str) -> dict[str, str]:
    env = {**os.environ, "PYTHONIOENCODING": "cp1252", **extra}
    env.pop("PYTHONWARNDEFAULTENCODING", None)
    return env


def _run(
    args: list[str], env: dict[str, str], stdin: str = ""
) -> subprocess.CompletedProcess:
    return subprocess.run(  # noqa: S603
        [sys.executable, *args],
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        cwd=REPO_ROOT,
        env=env,
        check=False,
    )


def test_stats_prints_box_drawing_on_a_cp1252_console(tmp_path):
    """stats.py draws a ``═`` rule; cp1252 has no such character."""
    result = _run(
        ["-m", "parsimony.compression.stats"],
        _cp1252_env(PARSIMONY_COMPRESSION_DB_DIR=str(tmp_path)),
    )
    assert "UnicodeEncodeError" not in result.stderr, result.stderr
    assert result.returncode == 0, result.stderr


def test_cli_stats_prints_box_drawing_on_a_cp1252_console(tmp_path):
    """Support box-drawing output through the standalone CLI entry point.

    ``src/cli.py`` calls ``use_utf8_io()`` itself rather than inheriting it from
    stats.py, so it needs its own guard.
    """
    result = _run(
        ["-m", "parsimony.compression.cli", "stats"],
        _cp1252_env(PARSIMONY_COMPRESSION_DB_DIR=str(tmp_path)),
    )
    assert "UnicodeEncodeError" not in result.stderr, result.stderr
    assert result.returncode == 0, result.stderr






def test_wrap_prints_undecodable_command_output_on_a_cp1252_console():
    r"""The end-to-end worst case: undecodable *in*, un-encodable *out*.

    ``_run_command`` decodes the command's bytes with ``errors="replace"``,
    which substitutes ``\\ufffd`` — a character cp1252 cannot encode.  So the
    decode-side fix creates the encode-side crash unless both are handled.
    """
    # shlex.quote keeps a Windows executable path intact: wrap.py runs this
    # through bash, where the backslashes in C:\... would otherwise be eaten as
    # escapes and the interpreter would not be found.
    emit = (
        f'{shlex.quote(sys.executable)} -c "import sys; '
        f"sys.stdout.buffer.write(b'ok-\\x80-end')\""
    )
    result = _run(["parsimony/compression/wrap.py", emit], _cp1252_env())
    assert "UnicodeEncodeError" not in result.stderr, result.stderr
    assert result.returncode == 0, result.stderr
    assert "ok-" in result.stdout
    assert "-end" in result.stdout


#: "café" is a bad probe: its UTF-8 bytes (C3 A9) all *have* cp1252 meanings, so
#: a mis-decode yields mojibake rather than a crash and the test would pass with
#: the bug present.  "❌" encodes to E2 9D 8C, and 0x9D is undefined in cp1252 —
#: the very byte the first Windows CI run named.
UNDECODABLE_IN_CP1252 = "❌"


