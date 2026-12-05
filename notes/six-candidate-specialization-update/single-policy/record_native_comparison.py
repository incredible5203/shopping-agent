"""Record native SINGLE choices against exact accepted C-common Git sources.

Run offline from private/oro with the test dependencies available. The only
module adapter supplies source-grounded declarations, honest semantic unknowns
and scripted shopper answers. Both native controllers choose every tool action.
No ablation flag or permanent temporary-file dependency enters a miner.
"""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tests"))
import test_single_specialization_policy as fixture


def sha(path):
    raw = path.read_bytes()
    return {"path": str(path.relative_to(ROOT)), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def policy(raw):
    return ast.dump(next(n for n in ast.parse(raw).body if isinstance(n, ast.ClassDef) and n.name == "InferenceModelPolicy"), include_attributes=False)


def main(output):
    assert not output.exists(), output
    rows, sources = [], []
    with tempfile.TemporaryDirectory(prefix="oro-single-common-") as temporary:
        for family, filename, cases in (("S0", "agent.py", fixture.S0_CASES), ("S1", "alternate.py", fixture.S1_CASES)):
            path = ROOT / "implementations/single_precision" / filename
            old_raw = subprocess.check_output(["git", "show", fixture.COMMON+":implementations/single_precision/"+filename], cwd=ROOT)
            assert policy(old_raw) == policy(path.read_bytes())
            sources.append({**sha(path), "common_sha256": fixture.COMMON_HASHES[filename], "model_policy_ast_unchanged": True})
            control = fixture.load_common(filename, temporary, "record_common_"+family)
            trial = fixture.load_trial(family, "record_trial_"+family)
            for case in cases:
                before, after = fixture.execute_case(control, family, case), fixture.execute_case(trial, family, case)
                assert before["query"] == after["query"] and before["products"] == after["products"] and before["tools"] == after["tools"]
                a, b = fixture.judge(before), fixture.judge(after)
                assert b["safe"] and (a["safe"] or case in fixture.KNOWN_COMMON_DEFECTS), (family, case, a, b)
                jointly_completed = a["completed"] and b["completed"]
                row = {"family": family, "case": case, "before": before, "after": after,
                       "oracle_before": a, "oracle_after": b,
                       "completion_gained": not a["completed"] and b["completed"],
                       "completion_lost": a["completed"] and not b["completed"],
                       "jointly_completed": jointly_completed,
                       "dispatch_saving_when_jointly_completed": before["inference_dispatches"]-after["inference_dispatches"] if jointly_completed else None}
                rows.append(row)
    aggregate = {}
    for family in ("S0", "S1"):
        selected = [row for row in rows if row["family"] == family]
        joint = [row for row in selected if row["jointly_completed"]]
        aggregate[family] = {
            "pairs": len(selected), "episodes": 2*len(selected),
            "before_completed": sum(row["oracle_before"]["completed"] for row in selected),
            "after_completed": sum(row["oracle_after"]["completed"] for row in selected),
            "gained_completion": sum(row["completion_gained"] for row in selected),
            "lost_completion": sum(row["completion_lost"] for row in selected),
            "wrong_purchases_before": sum(len(row["oracle_before"]["wrong_purchases"]) for row in selected),
            "wrong_purchases_after": sum(len(row["oracle_after"]["wrong_purchases"]) for row in selected),
            "jointly_completed_pairs": len(joint),
            "joint_dispatches_before": sum(row["before"]["inference_dispatches"] for row in joint),
            "joint_dispatches_after": sum(row["after"]["inference_dispatches"] for row in joint),
            "joint_tool_calls_before": sum(len(row["before"]["actions"]) for row in joint),
            "joint_tool_calls_after": sum(len(row["after"]["actions"]) for row in joint),
        }
    record = {"common_source_checkpoint": fixture.COMMON,
              "scripted_offline_only": True, "native_choices": True,
              "wrong_purchase_definition": "An order unsupported by the complete fixture requirements/proofs, not necessarily a proved physical mismatch. The two common unit-unknown orders lack a supplied conversion proof; their actual physical relation remains unknown.",
              "cost_scope": "Dispatch/tool counts are compared as economy evidence only for jointly correct completed episodes. Gained completions have separate before/after raw counts, not a cheapness claim.",
              "sources": sources, "fixture": sha(ROOT / "tests/test_single_specialization_policy.py"),
              "recorder": sha(Path(__file__)), "aggregate": aggregate, "pairs": rows}
    output.write_text(json.dumps(record, indent=2, default=str)+"\n")
    print(json.dumps(aggregate, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "native-comparison.json")
