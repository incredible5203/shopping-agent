"""Seal or verify a read-only three-review assessment and its original inputs."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MANIFEST = HERE / "records-manifest.json"
SUMMARY = HERE / "verification.json"
DOCS = [ROOT / "notes/six-candidate-r15-update-plan.md",
        ROOT / "notes/kevin-wesley-anthony-r15-feedback.md"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def validate():
    before = json.loads((HERE / "before.json").read_text())
    assert git("branch", "--show-current").decode().strip() == before["branch"] == "master"
    for row in before["original_files"]:
        path = ROOT / row["path"]
        assert path.stat().st_size == row["bytes"] and sha(path) == row["sha256"], row["path"]
        assert bool(path.stat().st_mode & 0o111) == (row["mode"] == "100755"), row["path"]
    for row in before["targets"] + before["reviews"]:
        assert sha(ROOT / row["path"]) == row["sha256"], row["path"]
    candidates = json.loads((ROOT / "miners/six-candidates.json").read_text())["candidates"]
    assert len(candidates) == 6
    for row in candidates:
        assert (ROOT / row["source"]["path"]).read_bytes() == (ROOT / row["artifact"]).read_bytes()
    public = ROOT.parents[1] / "public/oro"
    assert subprocess.check_output(["git", "-C", str(public), "rev-parse", "HEAD"]).decode().strip() == before["public_reference"]["commit"]
    assert not subprocess.check_output(["git", "-C", str(public), "status", "--porcelain"]).strip()
    for label in ("candidate-manifest-check", "historical-preservation-check"):
        row = json.loads((HERE / (label + ".json")).read_text())
        assert row["returncode"] == 0 and row["before"] == row["after"], label
        for path, digest in row["before"].items():
            assert sha(ROOT / path) == digest, (label, path)
        for suffix in ("stdout", "stderr"):
            assert sha(HERE / (label + "." + suffix)) == row[suffix + "_sha256"], label
    counts = {}
    family_records = {}
    for family in ("single", "multi", "mixed"):
        report = HERE / family / "report.md"
        assert report.is_file()
        record = json.loads((HERE / family / "findings.json").read_text())
        rows = record.get("all_findings", record.get("findings"))
        assert rows and len({(row["reviewer"], row["id"]) for row in rows}) == len(rows)
        counts[family] = len(rows)
        for row in rows:
            assert row["status"].replace(" ", "_") in {"confirmed", "partially_supported", "rejected", "unresolved"}
            # Operational/provenance claims can have no implementation span.
            # Require the explicit field without inventing code evidence.
            assert isinstance(row["source_evidence"], (str, list))
            for key in ("reason", "probe_evidence", "proposed_bounded_change", "positive_acceptance", "adverse_acceptance"):
                assert row[key], (family, row["id"], key)
        if family == "single":
            owned = json.loads((HERE / family / "preservation.json").read_text())["new_file_manifest_excluding_this_self_record"]
            base = ROOT
        else:
            owned = json.loads((HERE / family / "manifest.json").read_text())["files"]
            base = HERE / family
        for relative, binding in owned.items():
            path = base / relative
            assert path.stat().st_size == binding["bytes"] and sha(path) == binding["sha256"], (family, relative)
        family_records[family] = len(owned)
    links = 0
    for doc in DOCS + sorted(HERE.rglob("*.md")):
        for target in re.findall(r"\]\(([^\n)]+)\)", doc.read_text()):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = unquote(target.split("#", 1)[0].strip("<>"))
            path = doc.parent / target
            if not path.exists():
                match = re.fullmatch(r"(.+):([1-9][0-9]*)(?:-[0-9]+)?", str(path))
                assert match, (doc, target)
                path = Path(match[1])
                assert path.is_file() and int(match[2]) <= len(path.read_text().splitlines()), (doc, target)
            links += 1
    return {"scope": "Assessment only; no miner/source/test/original review changes.",
            "starting_commit": before["starting_commit"],
            "original_files_unchanged": len(before["original_files"]),
            "review_documents_bound": len(before["reviews"]),
            "source_artifact_pairs_unchanged": 6,
            "finding_dispositions": counts,
            "family_manifest_records_verified": family_records,
            "finding_count_warning": "Reviewer-qualified dispositions overlap; these are not independent defects or episodes.",
            "local_links_checked": links,
            "public_reference_clean_and_pinned": True}


def files():
    paths = sorted(set(DOCS + [p for p in HERE.rglob("*") if p.is_file() and p != MANIFEST]))
    return [{"path": str(p.relative_to(ROOT)), "bytes": p.stat().st_size, "sha256": sha(p)} for p in paths]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seal", action="store_true")
    parser.add_argument("--committed", action="store_true")
    args = parser.parse_args()
    summary = validate()
    if args.seal:
        assert not args.committed
        with SUMMARY.open("x") as handle:
            json.dump(summary, handle, indent=2)
            handle.write("\n")
        record = {"scope": "New assessment files only; original inputs bound in before.json.", "files": files()}
        with MANIFEST.open("x") as handle:
            json.dump(record, handle, indent=2)
            handle.write("\n")
    else:
        assert json.loads(SUMMARY.read_text()) == summary
        assert json.loads(MANIFEST.read_text())["files"] == files(), "New or changed assessment evidence after seal"
    if args.committed:
        for row in files() + [{"path": str(MANIFEST.relative_to(ROOT))}]:
            assert git("show", "HEAD:" + row["path"]) == (ROOT / row["path"]).read_bytes(), row["path"]
        assert not git("status", "--porcelain").strip()
    print(json.dumps(dict(summary, committed=args.committed, records=len(files()))))


if __name__ == "__main__":
    main()
