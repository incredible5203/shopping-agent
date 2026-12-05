"""Authenticate unchanged review targets/history and bind new assessment files."""
from __future__ import annotations

import ast
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
START = "ad1bc90abf92de1a95741a5de8f855a69c98a226"


def record(path):
    payload = path.read_bytes()
    return {"path": str(path.relative_to(ROOT)), "bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest()}


def main():
    before = json.loads((OUT / "before.json").read_bytes())
    assert before["starting_commit"] == START
    original_tree = subprocess.check_output(
        ["git", "ls-tree", "-r", "-z", "--full-tree", START], cwd=ROOT)
    original = []
    for entry in original_tree.split(b"\0"):
        if not entry:
            continue
        meta, name = entry.split(b"\t", 1)
        mode, kind, oid = meta.decode().split()
        assert kind == "blob"
        original.append({"path": name.decode(), "mode": mode, "git_blob": oid})
    assert original == before["originals"]
    assert len(original) == before["original_file_count"] == 4845
    violations = []
    for row in original:
        path = ROOT / row["path"]
        payload = os.readlink(path).encode() if row["mode"] == "120000" else path.read_bytes()
        digest = hashlib.sha1(b"blob " + str(len(payload)).encode() + b"\0" + payload).hexdigest()
        if digest != row["git_blob"]:
            violations.append(row["path"])
    assert not violations, violations
    identity = json.loads((OUT / "identity.json").read_bytes())
    for row in identity["candidates"]:
        for key in ("source", "artifact"):
            actual = record(ROOT / row[key])
            assert actual["bytes"] == row["bytes"] < 900000
            assert actual["sha256"] == row["sha256"]
    previous = json.loads((ROOT / "notes/six-candidate-r5-remediation/manifest.json").read_bytes())
    for row in previous["files"]:
        assert record(ROOT / row["path"]) == row

    root_notes = [ROOT / "notes/wesley-six-candidate-r6-assessment.md",
                  ROOT / "notes/wesley-six-candidate-r6-feedback.md"]
    for family in ("single", "multi", "mixed"):
        assert (OUT / (family + ".md")).is_file()
    files = sorted({*root_notes, *(path for path in OUT.rglob("*")
                   if path.is_file() and path.name != "manifest.json"
                   and "__pycache__" not in path.parts)})
    allowed = {str(path.relative_to(ROOT)) for path in files}
    allowed.add(str((OUT / "manifest.json").relative_to(ROOT)))
    untracked = subprocess.check_output(
        ["git", "ls-files", "--others", "--exclude-standard", "-z"], cwd=ROOT
    ).decode().split("\0")
    assert not [path for path in untracked if path and path not in allowed]
    changed = set(subprocess.check_output(
        ["git", "diff", "--name-only", START], cwd=ROOT, text=True).splitlines())
    assert changed <= allowed, "Only new assessment files may change."

    syntax_count = 0
    link_count = 0
    for path in files:
        if path.suffix == ".py":
            ast.parse(path.read_bytes(), filename=str(path.relative_to(ROOT)))
            syntax_count += 1
        elif path.suffix == ".json":
            json.loads(path.read_bytes())
        elif path.suffix == ".md":
            for link in re.findall(r"\]\(([^)]+)\)", path.read_text()):
                if "://" in link or link.startswith("#"):
                    continue
                target = path.parent / link.split("#", 1)[0]
                assert target.exists() or target == OUT / "manifest.json", (path, link)
                link_count += 1
    branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip()
    assert branch == "master"
    public = ROOT / "../../public/oro"
    public_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=public, text=True).strip()
    assert public_commit == "cded183d1f67b74677a2e5600734a5b1064f9e90"
    assert not subprocess.check_output(["git", "status", "--porcelain"], cwd=public).strip()
    manifest = {
        "status": "assessment_complete_implementation_pending",
        "review_commit": START, "reviewed_delivery": "6a2e845",
        "branch": branch, "original_file_count": len(original),
        "unchanged_original_count": len(original), "violations": violations,
        "source_artifact_pairs_unchanged": 6,
        "previous_delivery_bound_files_unchanged": len(previous["files"]),
        "python_syntax_files_checked": syntax_count,
        "local_markdown_links_checked": link_count,
        "public_reference": {"commit": public_commit, "clean": True},
        "scope": "Independent offline assessment only. No miner/test/build-input edits, live or paid inference, archived winner execution, wallet operation, submission, external message or push. Prior 5924-case suite is authenticated historical evidence, not a fresh whole-suite run.",
        "files": [record(path) for path in files],
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({key: manifest[key] for key in (
        "status", "unchanged_original_count", "source_artifact_pairs_unchanged",
        "previous_delivery_bound_files_unchanged", "python_syntax_files_checked",
        "local_markdown_links_checked")} | {"bound_files": len(files)}))


if __name__ == "__main__":
    main()
