#!/usr/bin/env python3
"""Import local Skillmaster snapshots without executing or installing their contents.

Usage: python3 scripts/import_skillmaster.py ../Skillmaster
The snapshots remain unmodified; catalog IDs retain their source namespace.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil

REPO = Path(__file__).resolve().parents[1]
DEST = REPO / "parsimony" / "skillmaster"
SOURCES = {
    "andy": ("codex-skills-main", None),
    "ecc": ("ECC-main", "package.json"),
    "matt": ("skills-main", "package.json"),
}
EXCLUDED = {".DS_Store", ".git", "node_modules", "__pycache__", ".pytest_cache"}


def metadata(text, key):
    """Read the scalar fields used for discovery, without a YAML dependency."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return ""
    for i, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            break
        if line.startswith(key + ":"):
            value = line.split(":", 1)[1].strip()
            if value in (">", "|", ">-", "|-") or not value:
                continuation = []
                for following in lines[i + 1:]:
                    if following and not following[0].isspace():
                        break
                    continuation.append(following.strip())
                value = " ".join(continuation)
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            return value
    return ""


def component(source, path, text):
    parts = path.parts
    kind = None
    if path.name == "SKILL.md":
        # Canonical skills only: translated and host-specific copies stay in the snapshot.
        if (source == "andy" and len(parts) == 2) or parts[0] == "skills":
            kind = "skill"
    elif parts[0] in ("agents", "commands", "rules", "contexts", "workflows") and path.suffix == ".md":
        kind = {"agents": "agent", "commands": "command", "rules": "rule",
                "contexts": "context", "workflows": "workflow"}[parts[0]]
    elif parts[0] == "scripts" and path.suffix in (".js", ".mjs", ".py", ".sh", ".ps1"):
        kind = "script"
    elif parts[0] == "hooks" and path.suffix == ".json":
        kind = "hooks"
    if kind is None:
        return None
    name = path.parent.name if kind == "skill" else path.stem
    # Include bucket/subdirectory names so similarly named scripts and rules never collide.
    key = path.parent.as_posix() if kind == "skill" else path.with_suffix("").as_posix()
    if source == "andy" and kind == "skill":
        key = name
    elif "/" in key:
        key = key.split("/", 1)[1]
    description = metadata(text, "description")
    if not description:
        description = next((s.lstrip("# ").strip() for s in text.splitlines()
                            if s.startswith("# ")), name.replace("-", " "))
    return {"id": f"{source}:{kind}:{key}", "source": source, "kind": kind,
            "name": name, "description": description,
            "path": f"sources/{source}/{path.as_posix()}",
            "experimental": source == "matt" and "in-progress" in parts,
            "disable_model_invocation": metadata(text, "disable-model-invocation") == "true"}


def collect(root):
    files, entries, sources, findings = [], [], {}, []
    for source, (directory, package) in SOURCES.items():
        origin = root / directory
        if not origin.is_dir():
            raise ValueError(f"missing source directory: {origin}")
        pkg = json.loads((origin / package).read_text(encoding="utf-8")) if package else {}
        sources[source] = {"directory": directory, "version": pkg.get("version"),
                           "declared_license": pkg.get("license", "not supplied"),
                           "root_license_present": any((origin / name).is_file()
                                                       for name in ("LICENSE", "LICENSE.md", "LICENSE.txt", "LICENCE"))}
        if not sources[source]["root_license_present"]:
            findings.append({"source": source, "issue": "missing-root-license"})
        for path in sorted(origin.rglob("*")):
            rel = path.relative_to(origin)
            if any(p in EXCLUDED for p in rel.parts) or path.suffix in (".pyc", ".pyo"):
                continue
            if path.is_symlink():
                # Materialise only internal file links; never traverse outside the snapshot.
                target = path.resolve()
                if not target.is_relative_to(origin.resolve()) or not target.is_file():
                    findings.append({"source": source, "issue": "excluded-symlink", "path": rel.as_posix()})
                    continue
            if not path.is_file():
                continue
            data = path.read_bytes()
            record = {"source": source, "path": rel.as_posix(), "bytes": len(data),
                      "sha256": hashlib.sha256(data).hexdigest(),
                      "executable": bool(path.stat().st_mode & 0o111)}
            if path.is_symlink():
                record["materialized_symlink"] = str(path.readlink())
            files.append(record)
            text = data.decode("utf-8", errors="replace")
            entry = component(source, rel, text)
            if entry:
                entries.append(entry)
        manifest = origin / ".claude-plugin" / "plugin.json"
        if manifest.is_file():
            refs = json.loads(manifest.read_text(encoding="utf-8")).get("skills", [])
            for ref in [refs] if isinstance(refs, str) else refs:
                target = origin / ref
                if not (target / "SKILL.md").is_file() and not (
                        target.is_dir() and any(target.rglob("SKILL.md"))):
                    findings.append({"source": source, "issue": "missing-manifest-skill", "path": ref})
    counts = dict(sorted(Counter(e["kind"] for e in entries).items()))
    digest = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
    snapshot = {"schema_version": 1, "sources": sources, "sha256": digest,
                "file_count": len(files), "bytes": sum(f["bytes"] for f in files),
                "components": counts, "findings": findings, "files": files}
    catalog = {"schema_version": 1, "snapshot_sha256": digest,
               "entries": sorted(entries, key=lambda e: e["id"])}
    return snapshot, catalog


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args(argv)
    snapshot, catalog = collect(args.source)
    # Refuse to overwrite edited snapshots. Remove obsolete files only in a separate sync.
    for item in snapshot["files"]:
        dest = DEST / "sources" / item["source"] / item["path"]
        if dest.exists() and hashlib.sha256(dest.read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError(f"snapshot differs: {dest}; review changes before replacing it")
    for item in snapshot["files"]:
        source = item["source"]
        dest = DEST / "sources" / source / item["path"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(args.source / SOURCES[source][0] / item["path"], dest)
    for name, doc in (("snapshot.json", snapshot), ("catalog.json", catalog)):
        (DEST / name).write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Imported {snapshot['file_count']} files; components: {snapshot['components']}")
    for finding in snapshot["findings"]:
        print("source finding:", json.dumps(finding))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
