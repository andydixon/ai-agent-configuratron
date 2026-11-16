"""Exercise the catalog, immutable resources, execution boundary and shipped bundle."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

from parsimony import skillmaster


def test_canonical_collections_and_collision_handling():
    entries = skillmaster.search(kind="skill")
    assert {s: sum(e["source"] == s for e in entries) for s in ("andy", "ecc", "matt")} == {
        "andy": 5, "ecc": 314, "matt": 38}
    assert len({e["id"] for e in skillmaster.catalog()}) == len(skillmaster.catalog())
    assert skillmaster.resolve("securityaudit")["source"] == "andy"
    # ECC and Matt both supply code review instructions; neither may hide the other.
    matches = [e for e in skillmaster.catalog() if e["name"] == "code-review"]
    assert len(matches) > 1
    with pytest.raises(ValueError, match="ambiguous"):
        skillmaster.resolve("code-review")


def test_search_and_show_preserve_resources(capsys):
    results = skillmaster.search("python", source="ecc", kind="skill")
    assert any(e["name"] == "python-patterns" for e in results)
    assert skillmaster.main(["show", "securityaudit"]) == 0
    text = capsys.readouterr().out
    assert "Source root:" in text and "File:" in text
    assert "--fix" in text
    for entry in skillmaster.catalog():
        assert skillmaster.resource_path(entry["path"]).is_file()


def test_snapshot_files_are_exact_and_complete():
    assert skillmaster.verify() == []
    snapshot = json.loads((skillmaster.ROOT / "snapshot.json").read_text())
    assert len(snapshot["files"]) == snapshot["file_count"]
    assert (skillmaster.ROOT / "sources/ecc/skills/continuous-learning-v2/scripts/instinct-cli.py").is_file()
    assert (skillmaster.ROOT / "sources/ecc/.mcp.json").is_file()


def test_missing_and_escaping_paths_are_rejected(capsys):
    for path in ("../__init__.py", "/etc/passwd", "sources/../../__init__.py"):
        with pytest.raises(ValueError, match="leaves"):
            skillmaster.resource_path(path)
    assert skillmaster.main(["show", "absent"]) == 2
    assert "unknown component" in capsys.readouterr().err
    assert skillmaster.main(["exec", "securityaudit"]) == 2


def test_bridge_forwards_arguments_cwd_and_exit_status(monkeypatch, tmp_path):
    calls = []

    def run(argv, **kwargs):
        calls.append((argv, kwargs))
        return subprocess.CompletedProcess(argv, 17)

    monkeypatch.setattr(skillmaster.subprocess, "run", run)
    monkeypatch.setattr(skillmaster.shutil, "which", lambda name: "/runtime/" + name)
    assert skillmaster.main(["ecc", "--", "catalog", "a b", "$(touch bad)"], cwd=str(tmp_path)) == 17
    argv, kwargs = calls[0]
    assert argv[-3:] == ["catalog", "a b", "$(touch bad)"]
    assert argv[0] == "/runtime/node"
    assert kwargs["cwd"] == str(tmp_path)
    assert "shell" not in kwargs
    assert kwargs["env"]["CLAUDE_PLUGIN_ROOT"] == str(skillmaster.ROOT / "sources/ecc")


def test_optional_runtime_missing_is_actionable(monkeypatch, capsys):
    monkeypatch.setattr(skillmaster.shutil, "which", lambda name: None)
    assert skillmaster.main(["ecc"]) == 2
    assert "node is required" in capsys.readouterr().err


def test_bundle_works_without_source_checkout(tmp_path):
    from scripts.build_plugin import build
    bundle = Path(build(str(tmp_path / "marketplace")))
    result = subprocess.run([sys.executable, str(bundle / "scripts/bootstrap.py"), "cli",
                             "skillmaster", "show", "securityaudit"], cwd=tmp_path,
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    assert str(bundle / "lib/parsimony/skillmaster/sources/andy") in result.stdout
    assert "--fix" in result.stdout
    assert (bundle / "codex-skills/skillmaster/SKILL.md").is_file()
