"""Bind eighth-repair source gates, committed builds and preservation offline."""
from __future__ import annotations

import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
START = "fb006ca576097aec82374707739cd2fdaae90f00"
FAMILIES = {"single_precision": "01_single_precision", "multi_optimizer": "02_multi_optimizer",
            "mixed_adaptive": "03_mixed_adaptive"}
SOURCES = [f"implementations/{family}/{name}" for family in FAMILIES for name in ("agent.py", "alternate.py")]
NEW_TESTS = ["tests/test_" + family + "_r8_remediation.py" for family in ("single", "multi", "mixed")]
ALLOWED = {"AGENTS.md", "prepare_miners.py", "prepare_six_miners.py", "miners/registry.json",
           "miners/six-candidates.json", "tests/test_mixed_alternate_contracts.py"}
for family, folder in FAMILIES.items():
    ALLOWED.update(f"implementations/{family}/{name}" for name in ("agent.py", "alternate.py", "README.md", "ALTERNATE.md"))
    ALLOWED.update(f"miners/{folder}/{name}" for name in ("agent.py", "agent_v1.py", "README.md", "registry.json"))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", *args], cwd=cwd)


def record(path):
    path = Path(path)
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw), "sha256": sha(raw)}


def write_new(path, value):
    assert not path.exists(), f"Preserve prior evidence: {path}"
    path.write_text(json.dumps(value, indent=2) + "\n")


def tree():
    objects = {}
    for row in git("ls-tree", "-rz", START).split(b"\0"):
        if row:
            meta, name = row.split(b"\t", 1)
            _, kind, oid = meta.split()
            assert kind == b"blob"
            objects[name.decode()] = oid.decode()
    return objects


def authenticate():
    objects = tree()
    blobs = {}
    process = subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT,
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for oid in sorted(set(objects.values())):
            process.stdin.write((oid + "\n").encode())
            process.stdin.flush()
            actual, kind, size = process.stdout.readline().split()
            assert actual.decode() == oid and kind == b"blob"
            raw = process.stdout.read(int(size))
            assert len(raw) == int(size) and process.stdout.read(1) == b"\n"
            blobs[oid] = {"bytes": len(raw), "sha256": sha(raw)}
    finally:
        process.stdin.close()
        process.stdout.close()
        assert process.wait() == 0
    return objects, blobs


def snapshot():
    objects, blobs = authenticate()
    original = [{"path": path, "git_blob_sha1": oid, **blobs[oid]} for path, oid in sorted(objects.items())]
    write_new(OUT / "before.json", {"starting_commit": START, "starting_tree": git("rev-parse", START + "^{tree}").decode().strip(),
        "provenance": "Authenticated immutable starting Git tree; current source work may already have begun. Not a fabricated pre-run working-tree observation.",
        "original_file_count": len(original), "authenticated_git_blobs": len(blobs), "original_files": original,
        "candidate_inventory": json.loads(git("show", START + ":miners/six-candidates.json"))})
    print(json.dumps({"original_files": len(original), "authenticated_git_blobs": len(blobs)}))


def preserve():
    before = json.loads((OUT / "before.json").read_bytes())
    objects, blobs = authenticate()
    assert before["starting_commit"] == START
    assert {row["path"]: row["git_blob_sha1"] for row in before["original_files"]} == objects
    assert len(blobs) == before["authenticated_git_blobs"]
    changed = []
    for row in before["original_files"]:
        assert {k: row[k] for k in ("bytes", "sha256")} == blobs[row["git_blob_sha1"]]
        path = ROOT / row["path"]
        assert path.is_file() and not path.is_symlink(), row["path"]
        current = record(path)
        if any(current[k] != row[k] for k in ("bytes", "sha256")):
            assert row["path"] in ALLOWED, "Unauthorized historical edit: " + row["path"]
            changed.append({"before": row, "after": current})
    selector = "tests/test_mixed_alternate_contracts.py"
    old = git("show", START + ":" + selector)
    assert (ROOT / selector).read_bytes() == old.replace(b"mixed_adaptive.transaction_workflow.v8'", b"mixed_adaptive.transaction_workflow.v9'")
    for source in SOURCES:
        def policy(raw):
            rows = [node for node in ast.parse(raw).body if isinstance(node, ast.ClassDef) and node.name == "InferenceModelPolicy"]
            assert len(rows) == 1
            return ast.dump(rows[0], include_attributes=False)
        assert policy((ROOT / source).read_bytes()) == policy(git("show", START + ":" + source)), source
    public = (ROOT / "../../public/oro").resolve()
    public_head = git("rev-parse", "HEAD", cwd=public).decode().strip()
    assert public_head == "cded183d1f67b74677a2e5600734a5b1064f9e90"
    assert not git("status", "--porcelain", "--untracked-files=all", cwd=public)
    return {"valid": True, "starting_commit": START, "original_file_count": len(objects),
            "authenticated_git_blobs": len(blobs), "unchanged_original_count": len(objects) - len(changed),
            "authorized_changed_original_count": len(changed), "authorized_changes": changed,
            "old_review_probe_output_baseline_control_winner_bytes_preserved": True,
            "inference_model_policy_ast_unchanged": True,
            "existing_test_change": "Only current MIXED alternate identity selector v8 to v9; all old behavioral assertions unchanged.",
            "public_reference": {"commit": public_head, "clean": True}}


def preflight(label):
    sys.path.insert(0, str(ROOT))
    import prepare_miners
    rows = []
    for source in SOURCES:
        raw = (ROOT / source).read_bytes()
        rows.append({**record(ROOT / source), "preflight": prepare_miners.preflight_source(raw),
                     "inference_policy": prepare_miners.validate_model_contract(raw)})
    write_new(OUT / (label + ".json"), {"valid": True, "candidates": rows})
    print(json.dumps({"valid": True, "source_files": 6, "largest_bytes": max(row["bytes"] for row in rows)}))


def totals(path):
    root = ET.parse(path).getroot()
    suites = root.findall("testsuite") if root.tag == "testsuites" else [root]
    return {key: sum(int(suite.get(key, "0")) for suite in suites) for key in ("tests", "failures", "errors", "skipped")}


def run_gate(label, artifact=False):
    targets = ["tests"] if artifact else NEW_TESTS + ["tests/test_independent_family_contracts.py", "tests/test_specialist_candidate_parity.py", "tests/test_r3_recorded_tf6.py"]
    names = [label + suffix for suffix in (".xml", ".out", "-invocation.json", "-result.json")]
    assert not any((OUT / name).exists() for name in names)
    inputs = {path: record(ROOT / path) for path in SOURCES + [str(p.relative_to(ROOT)) for p in sorted((ROOT / "tests").glob("*.py"))]}
    inventory = json.loads((ROOT / "miners/six-candidates.json").read_bytes())
    if artifact:
        for row in inventory["candidates"]:
            actual = record(ROOT / row["artifact"])
            assert actual["bytes"] == row["preflight"]["bytes"] < 900000
            assert actual["sha256"] == row["preflight"]["sha256"]
            assert (ROOT / row["source"]["path"]).read_bytes() == (ROOT / row["artifact"]).read_bytes()
            inputs[row["artifact"]] = actual
        for name, row in inputs.items():
            if not name.startswith("miners/"):
                assert sha(git("show", inventory["source_commit"] + ":" + name)) == row["sha256"], name
    policy = {"ORO_PARITY_ARTIFACTS": "1" if artifact else "0", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": "/tmp/oro-private-test-deps"}
    argv = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *targets, "--tb=short",
            "--junitxml=" + str((OUT / names[0]).relative_to(ROOT)), "-o", "junit_family=legacy"]
    invocation = {"argv": argv, "environment": policy, "inputs_before": inputs,
                  "started_at_utc": datetime.now(timezone.utc).isoformat(), "artifact_mode": artifact,
                  "committed_build_inputs": inventory["source_commit"] if artifact else None}
    write_new(OUT / names[2], invocation)
    with (OUT / names[1]).open("wb") as stream:
        code = subprocess.call(argv, cwd=ROOT, env={**os.environ, **policy}, stdout=stream, stderr=subprocess.STDOUT)
    after = {name: record(ROOT / name) for name in inputs}
    result = {"exit_code": code, "stable_inputs": inputs == after, "inputs_after": after,
              "stdout": record(OUT / names[1])}
    if (OUT / names[0]).exists():
        result.update({"junit": record(OUT / names[0]), "totals": totals(OUT / names[0])})
    write_new(OUT / names[3], result)
    print(json.dumps({key: value for key, value in result.items() if key != "inputs_after"}), flush=True)
    assert code == 0 and result["stable_inputs"]
    assert result["totals"]["tests"] > 0 and all(result["totals"][key] == 0 for key in ("failures", "errors", "skipped"))


def freeze(label, preflight_label):
    result = json.loads((OUT / (label + "-result.json")).read_bytes())
    invocation = json.loads((OUT / (label + "-invocation.json")).read_bytes())
    assert result["exit_code"] == 0 and result["stable_inputs"]
    assert invocation["environment"]["ORO_PARITY_ARTIFACTS"] == "0"
    assert result["totals"]["failures"] == result["totals"]["errors"] == result["totals"]["skipped"] == 0
    assert invocation["inputs_before"] == result["inputs_after"]
    assert record(OUT / (label + ".xml")) == result["junit"]
    assert record(OUT / (label + ".out")) == result["stdout"]
    for name, row in result["inputs_after"].items():
        assert record(ROOT / name) == row
    root = ET.parse(OUT / (label + ".xml")).getroot()
    classnames = {case.get("classname", "") for case in root.iter("testcase")}
    assert all(any(Path(path).stem in name for name in classnames) for path in NEW_TESTS)
    preflight_path = OUT / (preflight_label + ".json")
    preflight_result = json.loads(preflight_path.read_bytes())
    assert preflight_result["valid"] and len(preflight_result["candidates"]) == 6
    assert {row["path"]: (row["bytes"], row["sha256"]) for row in preflight_result["candidates"]} == {
        path: (record(ROOT / path)["bytes"], record(ROOT / path)["sha256"]) for path in SOURCES}
    write_new(OUT / "source-freeze.json", {"starting_commit": START,
        "sources": [record(ROOT / name) for name in SOURCES], "new_tests": [record(ROOT / name) for name in NEW_TESTS],
        "source_preflight": record(preflight_path),
        "passing_source_gate": {"invocation": record(OUT / (label + "-invocation.json")),
                                "result": record(OUT / (label + "-result.json")), "totals": result["totals"]},
        "scope": "Actual stable source-mode new R8, independent primary-family contracts, specialist parity and recorded TF6 gate; broader family gates supplement it. Published R14 is development evidence, no future corpus inspected."})
    print(json.dumps({"frozen_sources": 6, "new_modules": 3, "source_tests": result["totals"]["tests"]}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("snapshot", "preserve", "preflight", "source", "artifact", "freeze"))
    parser.add_argument("--label", default="source-final")
    parser.add_argument("--preflight-label", default="source-preflight")
    args = parser.parse_args()
    if args.action == "snapshot":
        snapshot()
    elif args.action == "preserve":
        report = preserve()
        write_new(OUT / (args.label + ".json"), report)
        print(json.dumps({k: report[k] for k in ("valid", "original_file_count", "unchanged_original_count", "authorized_changed_original_count")}))
    elif args.action == "preflight":
        preflight(args.label)
    elif args.action in ("source", "artifact"):
        run_gate(args.label, artifact=args.action == "artifact")
    else:
        freeze(args.label, args.preflight_label)
