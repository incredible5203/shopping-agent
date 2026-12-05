"""Read-only contract assessment; writes only the selected new JSON report."""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

PRIVATE = Path(__file__).resolve().parents[2]
PUBLIC = PRIVATE.parent.parent / "public/oro"
HERE = Path(__file__).resolve().parent


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(root: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def witness(path: Path) -> dict:
    return {"path": str(path.relative_to(PRIVATE)) if path.is_relative_to(PRIVATE)
            else str(path.relative_to(PUBLIC)), "bytes": path.stat().st_size,
            "sha256": sha(path)}


def main() -> None:
    targets = []
    for family, folder in [("single_precision", "01_single_precision"),
                           ("multi_optimizer", "02_multi_optimizer"),
                           ("mixed_adaptive", "03_mixed_adaptive")]:
        for source, artifact in [("agent.py", "agent.py"), ("alternate.py", "agent_v1.py")]:
            src = PRIVATE / "implementations" / family / source
            out = PRIVATE / "miners" / folder / artifact
            targets.append({"source": witness(src), "artifact": witness(out),
                            "identical": src.read_bytes() == out.read_bytes()})
    reviews = [witness(path) for path in sorted((PRIVATE / "miners").glob(
        "*/REVIEW_*_six_candidates_r11.md"))]
    probe_records = []
    for folder in [PRIVATE / "notes/review-evidence/kevin-probes/r11-7a65782",
                   PRIVATE / "notes/review-evidence/wesley-probes/round17-7a65782"]:
        entries = [witness(path) for path in sorted(folder.rglob("*")) if path.is_file()]
        digest = hashlib.sha256(json.dumps(entries, sort_keys=True).encode()).hexdigest()
        probe_records.append({"path": str(folder.relative_to(PRIVATE)),
                              "file_count": len(entries), "inventory_sha256": digest,
                              "files": entries})
    episodes = []
    for filename in ["TF5-ranking-200000.json", "TF6-recovery-200000.json"]:
        path = PUBLIC / "trajectory-viewer/tests/fixtures/oro-episodes" / filename
        episode = json.loads(path.read_text())["episode"]
        observations = [row for row in episode["ledger"]
                        if row.get("kind") == "observation"]
        searches = [{"turn": row.get("turn"), "keys": sorted(row["payload"]),
                     "result_count": len(row["payload"].get("results", [])),
                     "declares_complete": row["payload"].get("complete"),
                     "total": row["payload"].get("total")}
                    for row in observations if isinstance(row.get("payload"), dict)
                    and row["payload"].get("action") in {"search", "filter"}]
        episodes.append({"file": witness(path), "query": episode["bootstrap"]["policy_view"]["query"],
                         "max_steps": episode["bootstrap"]["policy_view"]["max_steps"],
                         "searches": searches,
                         "acknowledgements": [row["payload"] for row in observations
                                              if row.get("payload") == {"sent": True}],
                         "completed": episode["outcome"],
                         "correct": episode["verdict"].get("correct"),
                         "checks": episode["verdict"].get("checks")})
    # Indistinguishable top-k observations cannot prove a global objective.
    visible = [{"sku": "visible", "price": 30, "stock": True}]
    extended = visible + [{"sku": "not-returned", "price": 20, "stock": True}]
    top_k_counterexample = {"identical_observation": {"results": visible, "returned": 1},
                            "world_a_cheapest": min(visible, key=lambda x: x["price"])["sku"],
                            "world_b_cheapest": min(extended, key=lambda x: x["price"])["sku"],
                            "note": "An unreturned candidate can dominate; this is a logical counterexample, not an agent run."}
    report = {
        "private_review_head": git(PRIVATE, "rev-parse", "HEAD"),
        "public_head": git(PUBLIC, "rev-parse", "HEAD"),
        "delivery": "7a65782",
        "all_targets_equal_sources": all(row["identical"] for row in targets),
        "targets": targets, "reviews": reviews, "published_probe_inventories": probe_records,
        "public_contract_files": [witness(PUBLIC / name) for name in [
            "docs/miner-guide.md", "src/search_engine/worlds.py",
            "subnet/validator/session_registry.py",
            "subnet/tests/validator/test_session_registry.py"]],
        "episodes": episodes, "top_k_counterexample": top_k_counterexample,
        "findings": {
            "search_completion": "Recorded search/filter responses have no complete/total witness; a finite top-k set is not exhaustive.",
            "empty_query": "Public search_engine/worlds.py returns no hits for an empty analyzed query; an empty query is not catalog enumeration.",
            "acknowledgement": "sent:true proves delivery only, not shopper approval or product eligibility.",
            "terminal": "finished is terminal status, not a correctness verdict; both example trajectories are incorrect.",
            "retry": "Replay is safe only for the identical action and same step; an advanced step or different action is not the same retry.",
            "no_effect": "Invalid arguments, unknown tools and refused budget calls are documented as not running. Arbitrary business error plus finished:false alone does not establish no side effects.",
        },
    }
    output = HERE / "public-contract-audit.json"
    if output.exists():
        raise SystemExit("Refusing to overwrite an existing assessment report")
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"targets": len(targets), "reviews": len(reviews),
                      "targets_match": report["all_targets_equal_sources"],
                      "episodes": [{"file": row["file"]["path"], "correct": row["correct"],
                                    "searches": len(row["searches"])} for row in episodes],
                      "report": str(output.relative_to(PRIVATE))}))


if __name__ == "__main__":
    main()
