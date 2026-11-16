"""On-demand access to the local Skillmaster collections.

The imported code is data until a user explicitly invokes the execution bridge.
It is never imported into Parsimony's hook process.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def catalog():
    return json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))["entries"]


def resolve(identifier):
    entries = catalog()
    matches = [e for e in entries if e["id"] == identifier]
    if not matches:
        matches = [e for e in entries if e["name"] == identifier]
    if len(matches) != 1:
        choices = ", ".join(e["id"] for e in matches)
        raise ValueError(f"ambiguous component {identifier!r}: {choices}" if matches
                         else f"unknown component: {identifier}")
    return matches[0]


def resource_path(relative):
    path = (ROOT / relative).resolve()
    if not path.is_relative_to((ROOT / "sources").resolve()):
        raise ValueError("component path leaves the source snapshots")
    if not path.is_file():
        raise ValueError(f"missing bundled resource: {relative}")
    return path


def search(query="", source=None, kind=None):
    words = query.casefold().split()
    return [e for e in catalog()
            if (source is None or e["source"] == source)
            and (kind is None or e["kind"] == kind)
            and all(w in (e["id"] + " " + e["description"]).casefold() for w in words)]


def verify():
    snapshot = json.loads((ROOT / "snapshot.json").read_text(encoding="utf-8"))
    failures = []
    for item in snapshot["files"]:
        rel = f"sources/{item['source']}/{item['path']}"
        try:
            path = resource_path(rel)
            if hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
                failures.append(rel + ": changed")
        except (OSError, ValueError) as error:
            failures.append(f"{rel}: {error}")
    return failures


def execute(path, source, argv, cwd):
    """Use argument arrays and inherit the terminal; preserve the caller's target repo."""
    runtime = {".js": "node", ".mjs": "node", ".sh": "bash", ".ps1": "pwsh"}.get(path.suffix)
    command = [sys.executable] if path.suffix == ".py" else [shutil.which(runtime) or runtime] if runtime else None
    if not command:
        raise ValueError(f"no execution adapter for {path.suffix}; use skillmaster path to inspect it")
    if runtime and not shutil.which(runtime):
        raise ValueError(f"{runtime} is required for this optional upstream tool")
    if path.suffix == ".ps1":
        command += ["-File"]
    env = os.environ.copy()
    source_root = str(ROOT / "sources" / source)
    env.update({"CLAUDE_PLUGIN_ROOT": source_root, "PLUGIN_ROOT": source_root,
                "ECC_ROOT": source_root} if source == "ecc" else {"SKILLMASTER_SOURCE_ROOT": source_root})
    result = subprocess.run(command + [str(path)] + list(argv), cwd=cwd, env=env)
    return result.returncode if result.returncode >= 0 else 128 - result.returncode


def main(argv=None, cwd=None):
    parser = argparse.ArgumentParser(prog="parsimony skillmaster",
                                     description="Search and use the bundled Skillmaster collections on demand.")
    sub = parser.add_subparsers(dest="action")
    for action in ("list", "search"):
        p = sub.add_parser(action)
        p.add_argument("query", nargs="*", help="words matched in IDs and descriptions")
        p.add_argument("--source", choices=("andy", "ecc", "matt"))
        p.add_argument("--kind", choices=("skill", "agent", "command", "rule", "context", "workflow", "script", "hooks"))
        p.add_argument("--json", action="store_true")
    for action in ("show", "path"):
        p = sub.add_parser(action)
        p.add_argument("identifier", help="catalog ID, or an unambiguous name")
    sub.add_parser("verify", help="check every imported file against the snapshot hashes")
    p = sub.add_parser("ecc", help="explicitly invoke ECC's optional Node CLI")
    p.add_argument("argv", nargs=argparse.REMAINDER)
    p = sub.add_parser("exec", help="explicitly run one catalogued upstream script")
    p.add_argument("identifier")
    p.add_argument("argv", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    try:
        if args.action is None:
            parser.print_help()
            return 0
        if args.action in ("list", "search"):
            entries = search(" ".join(args.query), args.source, args.kind)
            if args.json:
                print(json.dumps(entries, indent=2, ensure_ascii=False))
            else:
                for entry in entries:
                    print(f"{entry['id']}  {entry['description']}")
                print(f"{len(entries)} components")
            return 0
        if args.action == "verify":
            failures = verify()
            for failure in failures:
                print(failure, file=sys.stderr)
            print("Snapshot verification failed" if failures else "All Skillmaster snapshot files match")
            return 1 if failures else 0
        if args.action == "ecc":
            path = resource_path("sources/ecc/scripts/ecc.js")
            source = "ecc"
        else:
            entry = resolve(args.identifier)
            path = resource_path(entry["path"])
            source = entry["source"]
            if args.action == "path":
                print(path)
                return 0
            if args.action == "show":
                print(f"Component: {entry['id']}\nSource root: {ROOT / 'sources' / source}\nFile: {path}\n")
                print(path.read_text(encoding="utf-8"), end="")
                return 0
            if entry["kind"] != "script":
                raise ValueError("exec accepts scripts only; use show for agent instructions and workflows")
        forwarded = args.argv[1:] if args.argv[:1] == ["--"] else args.argv
        return execute(path, source, forwarded, cwd or os.getcwd())
    except (OSError, ValueError) as error:
        print(f"skillmaster: {error}", file=sys.stderr)
        return 2
