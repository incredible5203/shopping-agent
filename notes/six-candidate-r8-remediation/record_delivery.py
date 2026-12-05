"""Bind final eighth-repair delivery evidence after all offline gates pass."""
from __future__ import annotations

import ast
import json
from pathlib import Path
import re
from urllib.parse import unquote
import xml.etree.ElementTree as ET

from integration import ROOT, OUT, START, SOURCES, NEW_TESTS, ALLOWED, git, record, preserve, write_new


def historical_link_contexts():
    """Resolve byte-preserved snapshot links in their authenticated origins."""
    checkpoint = json.loads((OUT / "build-checkpoints.json").read_bytes())["source_checkpoint"]
    folder = OUT / "single"
    seal_path = folder / "seal.json"
    assert git("show", checkpoint + ":" + str(seal_path.relative_to(ROOT))) == seal_path.read_bytes()
    seal = json.loads(seal_path.read_bytes())
    origins = {}
    for name in ("manifest.json", "readme-manifest.json"):
        path = folder / "literal-unit-before" / name
        assert git("show", checkpoint + ":" + str(path.relative_to(ROOT))) == path.read_bytes()
        manifest = json.loads(path.read_bytes())
        for original, row in manifest["files"].items():
            snapshot = ROOT / row["snapshot"]
            assert row["original"] == seal["files"][original]
            actual = record(snapshot)
            assert {key: actual[key] for key in ("bytes", "sha256")} == row["original"]
            assert git("show", checkpoint + ":" + row["snapshot"]) == snapshot.read_bytes()
            origins[snapshot.resolve()] = (ROOT / original).resolve()
    assert len(origins) == 5
    return origins


def local_link_target(path, value, origins):
    origin = origins.get(path.resolve(), path.resolve())
    target = (origin.parent / unquote(value.split("#", 1)[0])).resolve()
    replacements = {original: snapshot for snapshot, original in origins.items()}
    return replacements.get(target, target)


def main():
    assert not (OUT / "manifest.json").exists()
    assert git("branch", "--show-current").decode().strip() == "master"
    registry = json.loads((ROOT / "miners/six-candidates.json").read_bytes())
    frozen = json.loads((OUT / "source-freeze.json").read_bytes())
    assert record(ROOT / frozen["source_preflight"]["path"]) == frozen["source_preflight"]
    preflight = json.loads((ROOT / frozen["source_preflight"]["path"]).read_bytes())
    assert preflight["valid"] and len(preflight["candidates"]) == 6
    assert {row["path"]: (row["bytes"], row["sha256"]) for row in preflight["candidates"]} == {
        row["path"]: (row["bytes"], row["sha256"]) for row in frozen["sources"]}
    gate = frozen["passing_source_gate"]
    for key in ("invocation", "result"):
        assert record(ROOT / gate[key]["path"]) == gate[key]
    source_invocation = json.loads((ROOT / gate["invocation"]["path"]).read_bytes())
    source_result = json.loads((ROOT / gate["result"]["path"]).read_bytes())
    assert source_invocation["environment"]["ORO_PARITY_ARTIFACTS"] == "0"
    assert source_result["exit_code"] == 0 and source_result["stable_inputs"]
    assert source_result["totals"] == gate["totals"]
    assert source_invocation["inputs_before"] == source_result["inputs_after"]
    assert all(source_result["totals"][key] == 0 for key in ("failures", "errors", "skipped"))
    for row in source_result["inputs_after"].values():
        assert record(ROOT / row["path"]) == row
    for key in ("stdout", "junit"):
        assert record(ROOT / source_result[key]["path"]) == source_result[key]
    result = json.loads((OUT / "artifact-final-result.json").read_bytes())
    prior_suite = json.loads(git("show", START + ":notes/six-candidate-r7-remediation/artifact-final-result.json"))
    assert prior_suite["exit_code"] == 0 and prior_suite["stable_inputs"]
    assert prior_suite["totals"] == {"tests": 9066, "failures": 0, "errors": 0, "skipped": 0}
    assert result["exit_code"] == 0 and result["stable_inputs"]
    assert result["totals"]["tests"] > 9066
    assert result["totals"]["failures"] == result["totals"]["errors"] == result["totals"]["skipped"] == 0
    invocation = json.loads((OUT / "artifact-final-invocation.json").read_bytes())
    assert invocation["environment"]["ORO_PARITY_ARTIFACTS"] == "1"
    assert invocation["inputs_before"] == result["inputs_after"]
    assert record(OUT / "artifact-final.xml") == result["junit"]
    assert record(OUT / "artifact-final.out") == result["stdout"]
    for path, row in result["inputs_after"].items():
        assert record(ROOT / path) == row
    checkpoints = json.loads((OUT / "build-checkpoints.json").read_bytes())
    assert checkpoints["committed_build_inputs"] == registry["source_commit"]
    git("merge-base", "--is-ancestor", checkpoints["source_checkpoint"], registry["source_commit"])
    for stage, checkpoint_key, binding_key in (
            ("primary", "source_checkpoint", "primary_build"),
            ("six", "committed_build_inputs", "six_build")):
        path = OUT / (stage + "-build-invocation.json")
        assert record(path) == checkpoints[binding_key]
        build_invocation = json.loads(path.read_bytes())
        assert build_invocation["checkpoint"] == checkpoints[checkpoint_key]
        assert build_invocation["stage"] == stage
        assert build_invocation["frozen_sources"] == frozen["sources"]
        assert build_invocation["new_tests"] == frozen["new_tests"]
        build_result = json.loads((OUT / (stage + "-build-result.json")).read_bytes())
        assert build_result["exit_code"] == 0
        for suffix, key in ((".out", "stdout"), (".err", "stderr")):
            assert record(OUT / (stage + "-build" + suffix)) == build_result[key]
    for row in frozen["sources"] + frozen["new_tests"]:
        assert record(ROOT / row["path"]) == row
        assert git("show", registry["source_commit"] + ":" + row["path"]) == (ROOT / row["path"]).read_bytes()
        assert git("show", checkpoints["source_checkpoint"] + ":" + row["path"]) == (ROOT / row["path"]).read_bytes()
    original = json.loads(git("show", START + ":miners/six-candidates.json"))
    old = {(row["family"], row["slot"]): row for row in original["candidates"]}
    for row in registry["candidates"]:
        assert row["development_baseline"] == old[(row["family"], row["slot"])]["development_baseline"]
        assert (ROOT / row["artifact"]).read_bytes() == (ROOT / row["source"]["path"]).read_bytes()
        actual = record(ROOT / row["artifact"])
        assert actual["bytes"] == row["preflight"]["bytes"] < 900000
        assert actual["sha256"] == row["preflight"]["sha256"]
    structure = json.loads((OUT / "structure.json").read_bytes())
    assert structure["candidate_count"] == 6 and structure["pair_count"] == 15
    assert structure["distinct_normalized_architectures"] == 6
    assert set(structure["files"]) == {row["family"] + "." + row["slot"] for row in registry["candidates"]}
    for row in registry["candidates"]:
        actual = structure["files"][row["family"] + "." + row["slot"]]
        assert actual["artifact"] == row["artifact"]
        assert actual["bytes"] == row["preflight"]["bytes"]
        assert actual["sha256"] == row["preflight"]["sha256"]
    checks = json.loads((OUT / "delivery-checks.json").read_bytes())
    assert checks["valid"] and len(checks["checks"]) == 4
    assert {row["name"] for row in checks["checks"]} == {
        "six-candidate-check", "review-history-check", "structure-check", "strategy-delivery-check"}
    for row in checks["checks"]:
        assert row["exit_code"] == 0
        for key in ("invocation", "stdout", "stderr"):
            assert record(ROOT / row[key]["path"]) == row[key]
        check_invocation = json.loads((ROOT / row["invocation"]["path"]).read_bytes())
        assert check_invocation["cwd"] == str(ROOT)
    delivery = json.loads((OUT / "strategy-delivery-validation.json").read_bytes())
    assert delivery["valid"]
    junit = ET.parse(OUT / "artifact-final.xml").getroot()
    new_counts = {Path(path).stem: sum(Path(path).stem in case.get("classname", "") for case in junit.iter("testcase")) for path in NEW_TESTS}
    assert all(new_counts.values())
    assert result["totals"]["tests"] == prior_suite["totals"]["tests"] + sum(new_counts.values())
    preservation = preserve()
    authored = sorted(path for path in OUT.rglob("*") if path.is_file())
    documents = [ROOT / "notes/six-candidate-r8-remediation.md"]
    historical_origins = historical_link_contexts()
    py_count = json_count = link_count = 0
    for path in authored:
        assert not path.is_symlink()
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
        for value in re.findall(r"\[[^\]\n]+\]\(([^)\n]+)\)", prose):
            value = value.strip().split(" \"", 1)[0].strip("<>")
            if not value or value.startswith(("#", "http://", "https://", "mailto:")):
                continue
            assert local_link_target(path, value, historical_origins).exists(), (path, value)
            link_count += 1
    write_new(OUT / "preservation.json", preservation)
    paths = set(authored + documents + [OUT / "preservation.json"] + [ROOT / name for name in ALLOWED | set(NEW_TESTS) if (ROOT / name).is_file()])
    report = {"schema_version": 1, "status": "implemented_and_verified_offline", "starting_commit": START,
              "source_checkpoint": checkpoints["source_checkpoint"], "committed_build_inputs": registry["source_commit"],
              "branch": "master", "candidate_count": 6,
              "generated_artifact_suite": {**result["totals"], "new_cases_by_module": new_counts,
                                           "environment": "ORO_PARITY_ARTIFACTS=1"},
              "delivery_checks": record(OUT / "delivery-checks.json"),
              "preserved_existing_suite": {"starting_git_path": START + ":notes/six-candidate-r7-remediation/artifact-final-result.json",
                                           "totals": prior_suite["totals"]},
              "preservation": {key: value for key, value in preservation.items() if key != "authorized_changes"},
              "authored_record_validation": {"python_syntax_files": py_count, "json_files": json_count,
                                              "markdown_documents": len(documents), "local_links": link_count,
                                              "snapshot_markdown_links_checked_in_authenticated_original_context":
                                                  sum(path.suffix == ".md" for path in historical_origins)},
              "remaining_limits": "Bounded source and semantic evidence checks cannot prove arbitrary natural language or arbitrary dishonest model output. Unproved substantive content stays unresolved; direct and recovered completion differ. Offline tests do not establish live scores or server acceptance.",
              "scope": "Offline scripted actual-entrypoint and static verification only. No live inference, race, wallet, registration, submission, external message or push.",
              "future_corpus_policy": "Published R10-R14 is development evidence; no future unseen review corpus inspected.",
              "files": [record(path) for path in sorted(paths)],
              "self_binding": "Manifest excludes itself; final Git commit binds it."}
    write_new(OUT / "manifest.json", report)
    print(json.dumps({"status": report["status"], "tests": result["totals"]["tests"],
                      "new_cases": new_counts, "bound_files": len(report["files"])}))


if __name__ == "__main__":
    main()
