"""Bind the eighth assessment to unchanged reviewed files and new evidence."""
from __future__ import annotations

import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
REVIEWED = "0e4b26de57be8548a31923ce86f174501ec97a97"
PUBLIC = "cded183d1f67b74677a2e5600734a5b1064f9e90"


def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", *args], cwd=cwd)


def record(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


def save(name, value):
    path = OUT / name
    assert not path.exists(), f"Preserve existing evidence: {path}"
    path.write_text(json.dumps(value, indent=2) + "\n")


def originals(commit):
    rows = []
    for entry in git("ls-tree", "-rz", commit).split(b"\0"):
        if not entry:
            continue
        meta, name = entry.split(b"\t", 1)
        mode, kind, oid = meta.split()
        assert mode in (b"100644", b"100755") and kind == b"blob"
        path = ROOT / name.decode()
        assert path.is_file() and not path.is_symlink(), path
        raw = path.read_bytes()
        header = b"blob " + str(len(raw)).encode() + b"\0"
        assert hashlib.sha1(header + raw).hexdigest() == oid.decode(), path
        rows.append({**record(path), "git_blob_sha1": oid.decode()})
    return rows


def candidates():
    manifest = json.loads((ROOT / "miners/six-candidates.json").read_bytes())
    rows = []
    for candidate in manifest["candidates"]:
        artifact = ROOT / candidate["artifact"]
        source = ROOT / candidate["source"]["path"]
        raw = artifact.read_bytes()
        assert raw == source.read_bytes()
        assert raw == git("show", REVIEWED + ":" + candidate["artifact"])
        assert len(raw) < 900000
        assert hashlib.sha256(raw).hexdigest() == candidate["preflight"]["sha256"]
        rows.append({"family": candidate["family"], "slot": candidate["slot"],
                     "artifact": record(artifact), "source": record(source)})
    assert len(rows) == 6
    return rows


def public_reference():
    public = (ROOT / "../../public/oro").resolve()
    assert git("rev-parse", "HEAD", cwd=public).decode().strip() == PUBLIC
    assert not git("status", "--porcelain", "--untracked-files=all", cwd=public)
    return {"commit": PUBLIC, "clean": True}


def snapshot():
    assert git("branch", "--show-current").decode().strip() == "master"
    commit = git("rev-parse", "HEAD").decode().strip()
    rows = originals(commit)
    save("before.json", {"observed_at_utc": datetime.now(timezone.utc).isoformat(),
         "starting_commit": commit, "reviewed_delivery": REVIEWED,
         "original_file_count": len(rows), "original_files": rows,
         "candidates": candidates(), "public_reference": public_reference(),
         "scope": "Independent offline assessment only; no source, test, build or historical-record edits."})
    print(json.dumps({"starting_commit": commit, "authenticated_original_files": len(rows)}))


def finalize():
    before = json.loads((OUT / "before.json").read_bytes())
    rows = originals(before["starting_commit"])
    assert rows == before["original_files"]
    assert candidates() == before["candidates"]
    reference = public_reference()
    documents = [ROOT / ("notes/" + name) for name in (
        "wesley-six-candidate-r8-assessment.md", "wesley-six-candidate-r8-feedback.md")]
    authored = sorted(path for path in OUT.rglob("*") if path.is_file())
    syntax = json_count = link_count = 0
    for path in authored:
        assert not path.is_symlink()
        if path.suffix == ".py":
            ast.parse(path.read_bytes(), filename=str(path))
            syntax += 1
        elif path.suffix == ".json":
            json.loads(path.read_bytes())
            json_count += 1
        elif path.suffix == ".md":
            documents.append(path)
    for path in documents:
        prose = re.sub(r"^```[^\n]*\n.*?^```[^\n]*$", "", path.read_text(), flags=re.M | re.S)
        for value in re.findall(r"\[[^\]\n]+\]\(([^)\n]+)\)", prose):
            value = value.strip().split(' "', 1)[0].strip("<>")
            if not value or value.startswith(("#", "http://", "https://", "mailto:")):
                continue
            assert (path.parent / unquote(value.split("#", 1)[0])).exists(), (path, value)
            link_count += 1
    save("preservation.json", {"valid": True, "starting_commit": before["starting_commit"],
         "original_files_checked": len(rows), "unchanged_original_files": len(rows),
         "authorized_original_changes": 0, "candidates_unchanged": True,
         "all_original_reviews_probes_outputs_tests_bases_controls_winners_unchanged": True,
         "public_reference": reference})
    paths = sorted(set(authored + documents + [OUT / "preservation.json"]))
    report = {"status": "assessment_complete_repairs_not_implemented",
              "reviewed_delivery": REVIEWED, "starting_commit": before["starting_commit"],
              "original_files_unchanged": len(rows), "candidate_count": 6,
              "new_record_checks": {"python_syntax_files": syntax, "json_files": json_count,
                                    "markdown_documents": len(documents), "local_links": link_count},
              "scope": "Offline scripted replays and source/contract assessment. No live inference, race, wallet, registration, submission, external message or push.",
              "files": [record(path) for path in paths],
              "self_binding": "Manifest excludes itself; the final assessment Git commit binds it."}
    save("manifest.json", report)
    print(json.dumps({"status": report["status"], "original_files_unchanged": len(rows),
                      "bound_evidence_files": len(paths)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("snapshot", "finalize"))
    args = parser.parse_args()
    snapshot() if args.stage == "snapshot" else finalize()
