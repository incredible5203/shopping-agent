"""Validate planning consistency and unchanged targets; no miner execution."""
from __future__ import annotations

import ast
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
START = "782b2db5e8cc69e73bb580baf9e89fa658b913f2"
DOC = ROOT / "notes/six-candidate-specialization-update-plan.md"
IDS = ["S0", "S1", "M0", "M1", "X0", "X1"]


def git(*args: str, root: Path = ROOT) -> bytes:
    return subprocess.check_output(["git", "-C", str(root), *args])


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def save(name: str, obj) -> None:
    with (HERE / name).open("x", encoding="utf-8") as f:
        json.dump(obj, f, indent=2)
        f.write("\n")


def preserve() -> dict:
    changed = []
    count = 0
    for row in git("ls-tree", "-rz", START).split(b"\0"):
        if not row:
            continue
        meta, name = row.split(b"\t", 1)
        mode, kind, expected = meta.decode().split()
        assert kind == "blob"
        p = ROOT / name.decode()
        try:
            data = str(p.readlink()).encode() if mode == "120000" else p.read_bytes()
            actual = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
            if actual != expected:
                changed.append(name.decode())
        except FileNotFoundError:
            changed.append(name.decode())
        count += 1
    public = ROOT.parents[1] / "public/oro"
    public_head = git("rev-parse", "HEAD", root=public).decode().strip()
    public_status = git("status", "--porcelain=v1", "--untracked-files=no", root=public).decode()
    assert not changed, changed
    assert public_head == "cded183d1f67b74677a2e5600734a5b1064f9e90" and not public_status
    assert git("branch", "--show-current").decode().strip() == "master"
    return {"starting_commit": START, "starting_tree": git("rev-parse", START + "^{tree}").decode().strip(),
            "authenticated_original_files": count, "changed_original_files": changed,
            "public_commit": public_head, "public_tracked_status": public_status}


def check_plan() -> dict:
    plan = json.loads((HERE / "contracts.json").read_bytes())
    assert plan["reference_commit"] == START and plan["status"] == "planned_not_implemented"
    assert plan["runtime_consumed"] is False and plan["candidate_count"] == 6 and plan["family_count"] == 3
    assert plan["additional_submission_variants"] == 0 and not plan["baseline_promotion"]
    assert plan["optional_tuning_after_common_checkpoint"] and plan["future_heldout_after_source_freeze"]
    candidates = plan["candidates"]
    assert [r["id"] for r in candidates] == IDS
    assert len({r["artifact"] for r in candidates}) == 6
    current = json.loads((ROOT / "miners/six-candidates.json").read_bytes())
    current_by_artifact = {r["artifact"]: r for r in current["candidates"]}
    targets = []
    for candidate in candidates:
        row = current_by_artifact[candidate["artifact"]]
        assert candidate["family"] == row["family"] and candidate["source"] == row["source"]["path"]
        data = (ROOT / candidate["artifact"]).read_bytes()
        source = (ROOT / candidate["source"]).read_bytes()
        assert data == source and sha(data) == row["source"]["sha256"] and len(data) < 900000
        symbols = {n.name for n in ast.walk(ast.parse(source))
                   if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
        assert set(candidate["touchpoints"]) <= symbols, (candidate["id"], set(candidate["touchpoints"]) - symbols)
        targets.append({"id": candidate["id"], "artifact": candidate["artifact"], "source": candidate["source"],
                        "current_identity": row["implementation_id"], "bytes": len(data), "sha256": sha(data),
                        "existing_touchpoints_verified": candidate["touchpoints"]})
    expected = {"R1": {"S0", "S1"}, "R2": set(IDS), "R3": {"S0", "S1"}, "R4": {"M0", "M1"},
                "R5": {"M1"}, "R6": {"X0", "X1"}, "R7": {"X1"}, "R8": {"X1"}}
    assert {r["id"]: set(r["affected"]) for r in plan["mandatory_packages"]} == expected
    cohorts = {r["id"]: r for r in plan["cohorts"]}
    assert len(cohorts) == 6
    for row in candidates:
        assert cohorts[row["primary_cohort"]]["primary"] == row["id"]
    matrix = list(csv.DictReader(io.StringIO((HERE / "evaluation-matrix.csv").read_text())))
    assert len(matrix) == 6 and {r["cohort"] for r in matrix} == set(cohorts)
    for row in matrix:
        owner = cohorts[row["cohort"]]["primary"]
        assert row["primary_owner"] == owner
        assert {k for k in IDS if row[k] == "primary"} == {owner}
        assert all(row[k] in {"primary", "cross"} for k in IDS)
    diagnostic = plan["development_matrix"]
    assert diagnostic["cells"] == len(matrix) * len(IDS) == 36
    assert diagnostic["contrast_pairs_per_cohort"] == len(diagnostic["contrast_axes"]) == 8
    assert diagnostic["task_instances"] == 6 * 8 * 2 == 96
    assert diagnostic["candidate_executions_per_checkpoint"] == 96 * 6 == 576
    assert not diagnostic["statistically_sufficient"] and not diagnostic["independent_scenarios_claimed"]
    acceptance = plan["acceptance"]
    assert acceptance["whole_episode_includes_pre_event_costs"]
    assert acceptance["recovery_microbenchmarks_reported_separately"]
    assert acceptance["fresh_heldout_after_result_informed_changes"]
    assert acceptance["preserve_all_six_if_gain_unproven"] and not acceptance["require_improvement_in_every_cohort"]
    links = 0
    for dest in re.findall(r"\[[^\]]+\]\(([^)]+)\)", DOC.read_text()):
        target = re.sub(r":\d+$", "", dest.split("#", 1)[0].strip("<>"))
        resolved = (DOC.parent / target).resolve()
        assert resolved in {HERE / "validation.json", HERE / "manifest.json"} or resolved.exists(), dest
        links += 1
    return {"scope": "Planning/schema/source-identity consistency only; no behavioral or performance test executed.",
            "target_count": len(targets), "mandatory_package_count": len(expected), "evaluation_cells": 36,
            "planned_development_tasks": 96, "planned_executions_per_checkpoint": 576,
            "markdown_links_checked": links, "targets": targets}


def files() -> list[Path]:
    return sorted([DOC] + [p for p in HERE.rglob("*") if p.is_file() and p.name != "manifest.json"])


def main() -> None:
    preservation = preserve()
    checks = check_plan()
    if "--verify-only" in sys.argv:
        encoded = (HERE / "manifest.json").read_bytes()
        manifest = json.loads(encoded)
        assert {r["path"] for r in manifest["files"]} == {str(p.relative_to(ROOT)) for p in files()}
        for row in manifest["files"]:
            data = (ROOT / row["path"]).read_bytes()
            assert len(data) == row["bytes"] and sha(data) == row["sha256"], row["path"]
            if "--committed" in sys.argv:
                assert git("show", f"HEAD:{row['path']}") == data, row["path"]
        if "--committed" in sys.argv:
            assert git("show", f"HEAD:{(HERE / 'manifest.json').relative_to(ROOT)}") == encoded
        print(json.dumps({"preservation": preservation, "verified_new_files": len(manifest["files"]),
                          "plan_checks": {k: v for k, v in checks.items() if k != "targets"},
                          "committed": "--committed" in sys.argv}, indent=2))
        return
    assert git("rev-parse", "HEAD").decode().strip() == START and not git("diff", "--name-only", START)
    save("validation.json", {"preservation": preservation, "plan": checks,
                             "miner_changes": False, "new_behavior_or_performance_tests": False,
                             "builds_or_external_calls": False})
    save("manifest.json", {"reference_commit": START,
                           "scope": "New planning records; excludes this manifest, which is bound by the final Git commit.",
                           "files": [{"path": str(p.relative_to(ROOT)), "bytes": p.stat().st_size,
                                      "sha256": sha(p.read_bytes())} for p in files()]})
    print(json.dumps({"preservation": preservation, "plan_checks": {k: v for k, v in checks.items() if k != "targets"}}, indent=2))


if __name__ == "__main__":
    main()
