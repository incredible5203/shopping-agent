"""Validate and bind the assessment record without changing reviewed inputs."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote
import xml.etree.ElementTree as ET

from snapshot_inputs import START, DELIVERY, ROOT, OUT


def binding(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


def main():
    manifest_path = OUT / "manifest.json"
    assert not manifest_path.exists(), "Preserve a completed assessment manifest."
    assert subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip() == START
    assert subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip() == "master"
    subprocess.run([sys.executable, str(OUT / "verify_inputs.py"), "--check"], cwd=ROOT, check=True)
    before = json.loads((OUT / "before.json").read_bytes())
    preservation = json.loads((OUT / "preservation.json").read_bytes())
    assert preservation["valid"] and not preservation["violations"]
    authored = sorted(path for path in OUT.rglob("*") if path.is_file())
    assert not any(path.is_symlink() for path in authored)
    py_count = json_count = link_count = 0
    documents = [ROOT / "notes/wesley-six-candidate-r7-assessment.md",
                 ROOT / "notes/wesley-six-candidate-r7-feedback.md"]
    for path in authored:
        if path.suffix == ".py":
            ast.parse(path.read_bytes(), filename=str(path))
            py_count += 1
        elif path.suffix == ".json":
            json.loads(path.read_bytes())
            json_count += 1
        elif path.suffix == ".md":
            documents.append(path)
    for path in documents:
        prose = re.sub(r"^```[^\n]*\n.*?^```[^\n]*$", "", path.read_text(), flags=re.M | re.S)
        for target in re.findall(r"\[[^\]\n]+\]\(([^)\n]+)\)", prose):
            target = target.strip().split(" \"", 1)[0].strip("<>")
            if not target or target.startswith(("#", "https://", "http://", "mailto:")):
                continue
            target = unquote(target.split("#", 1)[0])
            assert (path.parent / target).exists(), (path, target)
            link_count += 1
    suite = ET.parse(OUT / "multi/focused-regression.xml").getroot().find("testsuite")
    assert suite is not None
    assert {key: int(suite.attrib[key]) for key in ("tests", "errors", "failures", "skipped")} == {
        "tests": 1082, "errors": 0, "failures": 0, "skipped": 0}
    structure = json.loads((OUT / "structure.json").read_bytes())
    assert structure["candidate_count"] == 6 and structure["pair_count"] == 15
    assert structure["distinct_normalized_architectures"] == 6
    paths = set(authored + documents)
    for row in before["candidates"]:
        paths.update((ROOT / row["artifact"], ROOT / row["source"]))
    for family in ("01_single_precision", "02_multi_optimizer", "03_mixed_adaptive"):
        paths.add(ROOT / "miners" / family / "REVIEW_Wesley_six_candidates_r7.md")
    paths.update((ROOT / "notes/wesley-six-candidate-r6-feedback-reply.md",
                  ROOT / "miners/six-candidates.json",
                  ROOT / "notes/six-candidate-r6-remediation/manifest.json"))
    report = {
        "status": "independently_assessed_requires_repairs",
        "starting_review_commit": START, "reviewed_delivery": DELIVERY,
        "source_checkpoint": "02b008e1059140bfeb2cdf16c889e518efd5470d",
        "committed_build_inputs": "3b3860e732eefc555cc52ad56ed83f079cbbf13b",
        "miner_repairs_implemented": False, "build_performed": False,
        "scope": "Offline scripted actual-entrypoint assessment and static source/provenance checks; no live inference, race, registration, submission or external message.",
        "preservation": preservation, "candidates": before["candidates"],
        "record_validation": {"python_syntax_files": py_count, "json_files": json_count,
                              "markdown_documents": len(documents), "local_markdown_links": link_count},
        "focused_existing_tests": {"tests": 1082, "failures": 0, "errors": 0, "skipped": 0},
        "historical_artifact_suite": {"tests": 6968, "rerun_for_this_assessment": False,
                                      "covers_new_unsafe_cases": False},
        "candidate_structure": {"files": 6, "pairs": 15, "server_acceptance_guarantee": False},
        "future_corpus_policy": "Published R13 is now development evidence; no future reviewer corpus inspected before the next repaired source freeze.",
        "files": [binding(path) for path in sorted(paths)],
        "self_binding": "The manifest excludes itself; the final Git commit binds it."
    }
    manifest_path.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"status": report["status"], "bound_files": len(report["files"]),
                      "unchanged_original_files": preservation["unchanged_original_count"],
                      "record_validation": report["record_validation"]}))


if __name__ == "__main__":
    main()
