#!/usr/bin/env python3
"""Compare baseline, Ponytail, Token-Saver, TokenEconomizer and Parsimony on what can be measured
without running a model.

    python scripts/compare.py --upstream DIR [--json]

DIR holds the upstream clones (`DIR/ponytail` is read for Ponytail's policy text). Two numbers
per arm, both deterministic and reproducible:

  * **session context**: tokens each arm adds to the model's context at session start, on a
    repository with nothing learned yet;
  * **command output**: tokens the model receives for the 22 commands of the compression corpus
    (`parsimony/compression/audit.py`, Token-Saver's fixtures), each run once and succeeding.

Tokens are estimated as characters / 4. What this does NOT measure: model behaviour (whether a
policy produces smaller, correct changes), task success, cost of a real session, or learned
facts and tool pruning, which need many sessions. Those need agent runs; see docs/BENCHMARKS.md.
"""
import argparse
import json
import os
import re
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)


def tokens(text):
    return round(len(text) / 4)


def ponytail_context(upstream):
    """Ponytail's session-start block at its default level: its skill body filtered to `full`
    (Parsimony's `_filter` is a port of Ponytail's `filterSkillBodyForMode`)."""
    from parsimony import policy
    with open(os.path.join(upstream, "ponytail", "skills", "ponytail", "SKILL.md"),
              encoding="utf-8") as fh:
        body = re.sub(r"\A---\n.*?\n---\n", "", fh.read(), flags=re.S)
    return "PONYTAIL MODE ACTIVE — level: full\n\n" + policy._filter(body, "full")


def corpus_outputs():
    """{arm: tokens the model receives for the corpus}."""
    from parsimony.compression import audit, core
    from parsimony.compression import config as cconfig
    from parsimony.compression import posthoc
    from parsimony.runtime.config import LiveConfig
    settings = LiveConfig().compression_overrides()
    cconfig.configure(settings)
    raw = token_saver = parsimony = 0
    accepted = 0
    for s in audit.SCENARIOS:
        raw += tokens(s.output)
        # Token-Saver: its hook wrapped every command its policy accepted, and printed the
        # engine's result whatever the saving.
        if core.should_compress(s.command):
            token_saver += tokens(core.compress(s.command, s.output, exit_code=0).compressed)
        else:
            token_saver += tokens(s.output)
        done = posthoc.compress_finished(s.command, s.output, exit_code=0, session_id="compare",
                                         settings=settings)
        parsimony += tokens(done[0] if done else s.output)
        accepted += bool(done)
    return {"raw": raw, "token_saver": token_saver, "parsimony": parsimony,
            "scenarios": len(audit.SCENARIOS), "parsimony_replaced": accepted}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--upstream", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    os.environ["PARSIMONY_HOME"] = tempfile.mkdtemp(prefix="parsimony-compare-")
    from parsimony import policy
    out = corpus_outputs()
    ctx = {"baseline": 0, "ponytail": tokens(ponytail_context(args.upstream)),
           "token_saver": 0, "tokeneconomizer": 0,
           "parsimony": tokens(policy.render(policy.DEFAULT_MODE))}
    rows = [("baseline", ctx["baseline"], out["raw"]),
            ("Ponytail", ctx["ponytail"], out["raw"]),
            ("Token-Saver", ctx["token_saver"], out["token_saver"]),
            ("TokenEconomizer", ctx["tokeneconomizer"], out["raw"]),
            ("Parsimony", ctx["parsimony"], out["parsimony"])]
    if args.json:
        print(json.dumps({"rows": [dict(arm=a, session_context=c, command_output=o,
                                        total=c + o) for a, c, o in rows],
                          "corpus": out}, indent=2))
        return 0
    print(f"{out['scenarios']} corpus commands; Parsimony replaced the output of "
          f"{out['parsimony_replaced']} (the rest saved too little, or were not eligible)\n")
    print(f"{'arm':<16}{'session context':>16}{'command output':>16}{'total':>10}")
    for a, c, o in rows:
        print(f"{a:<16}{c:>16,}{o:>16,}{c + o:>10,}")
    print("\ntokens = characters / 4; no model was run (see the docstring for what this omits)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
