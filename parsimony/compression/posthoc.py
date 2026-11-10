"""Compress a command's output after it has run, for a host that lets a hook replace it.

Parsimony's replacement for Token-Saver's command rewrite. Token-Saver's Claude Code hook
rewrote each eligible Bash command to run through `wrap.py` and answered
`permissionDecision: "allow"`, which skips the person's permission prompt for that command.
Here the command runs exactly as the agent asked, under the agent's own permission check, and
only its finished output is compressed (Claude Code's `PostToolUse` `updatedToolOutput`). So
the command's side effects, exit status, signals and interactivity cannot change.

What is never compressed:

  * a command the shared eligibility policy refuses (`command_policy`: interactive programs,
    `sudo`, pipes into anything but a short safe filter, process substitution, ...);
  * a chain (`a && b`): its output cannot be split back into segments after the fact, so no
    segment's processor can be chosen safely;
  * a command prefixed `PARSIMONY_RAW=1`, the agent's way to ask for the full output;
  * output whose compression saves too little to be worth the change (`MIN_SAVING`).

The engine's own guarantees still apply: errors dropped by a processor are recovered, secrets it
recognises are masked, and a processor that fails falls back to the generic one.
"""
from __future__ import annotations

import re

from parsimony.compression import chain_utils
from parsimony.compression import config
from parsimony.compression import core
from parsimony.compression import delta
from parsimony.compression import engine as engine_lib

RAW_PREFIX = "PARSIMONY_RAW=1"
_RAW = re.compile(r"^\s*PARSIMONY_RAW=1\s")
# Replace the output only when it saves at least this share and this many characters.
MIN_SAVING = (0.10, 200)


def footer(result: core.CompressResult) -> str:
    """The line that tells the model its output was compressed, and how to get all of it."""
    return (f"[parsimony] output compressed by the {result.processor} processor "
            f"({result.original_len:,} -> {result.compressed_len:,} chars). For the full "
            f"output, run the command again prefixed with `{RAW_PREFIX}`.")


def compress_finished(
    command: str,
    output: str,
    *,
    exit_code: int | None,
    session_id: str = "",
    platform: str = "claude",
    settings: dict | None = None,
) -> tuple[str, core.CompressResult] | None:
    """The text to show instead of `output`, and the result behind it; None to leave it alone.

    Args:
        command: The command exactly as it ran.
        output: Its captured output (stdout, then stderr).
        exit_code: Its exit status, or None where the host does not say.
        session_id: The host's session id, which scopes diagnostic history.
        platform: The host, recorded with the savings.
        settings: Resolved compression settings (`LiveConfig.compression_overrides()`); None
            resolves them from the current directory.
    """
    if settings is not None:
        config.configure(settings)
    if not config.get("enabled") or not command or not output.strip():
        return None
    if _RAW.match(command):
        return None
    if len(chain_utils.split_chain_with_ops(command)) > 1:
        return None
    if not core.should_compress(command):
        return None
    cap = config.get("max_output_bytes")
    if cap and len(output.encode("utf-8", "replace")) > cap:
        return None                      # too large to process within a hook's budget
    primary = chain_utils.extract_primary_command(command)
    engine = engine_lib.CompressionEngine()
    result = core.compress(primary, output, engine=engine, exit_code=exit_code)
    if exit_code is not None:
        result = delta.apply(command, output, result, engine=engine, exit_code=exit_code,
                             session_id=session_id)
    core.audit_log(primary, result.processor, result.original_len, result.compressed_len)
    if result.is_mismatch:
        core.record_mismatches([(primary, result.attempted_processor, result.original_len)],
                               platform)
    share, chars = MIN_SAVING
    saved = result.original_len - result.compressed_len
    if not result.was_compressed or saved < chars or saved < share * result.original_len:
        return None
    core.record_saving(command, result.processor, result.original_len, result.compressed_len,
                       platform)
    return result.compressed.rstrip("\n") + "\n\n" + footer(result), result
