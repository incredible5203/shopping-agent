"""Recompute audit tables from the saved public qualifying evidence."""

import collections
import csv
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
BUILD = "452089163f19fa14ab5908fdff54bccdbc550e28"
ARTIFACTS = {
    "free": "miners/01_single_precision/agent.py",
    "win": "miners/02_multi_optimizer/agent.py",
    "mind": "miners/03_mixed_adaptive/agent.py",
}


def load(path):
    return json.loads(path.read_text())["response"]


def main():
    report = {"submitted_build_commit": BUILD, "agents": {}, "runs": []}
    episode_rows = []
    for name, artifact in ARTIFACTS.items():
        runs = load(RAW / name / "runs.json")
        index = load(RAW / name / "problems.json")
        goals = {row["task_id"]: row["goal_text"] for row in index["qualifying_tasks"]}
        owners = {}
        for result in index["generated_results"]:
            assert result["identity"]["detail_released"] is True
            for item in result["items"]["items"]:
                owners[item["episode_result_id"]] = item["eval_run_id"]
        categories, endings, tools, per_run = (
            collections.Counter(), collections.Counter(), collections.Counter(), {}
        )
        zero_steps = 0
        for path in sorted((RAW / name / "feedback").glob("*.json")):
            feedback = load(path)
            assert feedback["diagnostics_state"] == "available"
            episode = feedback["episode_result_id"]
            run = owners[episode]
            assert feedback["task_id"] in goals
            categories[feedback["failure_category"]] += 1
            endings[feedback["end_reason"]] += 1
            zero_steps += feedback["step_count"] == 0
            calls = [c for turn in feedback["interaction"] for c in turn.get("calls") or []]
            run_counts = per_run.setdefault(run, collections.Counter())
            run_counts["episodes"] += 1
            run_counts["zero_step_episodes"] += feedback["step_count"] == 0
            run_counts["environment_calls"] += len(calls)
            run_counts["passed"] += bool(feedback["passed"])
            for call in calls:
                tools[call["tool_name"]] += 1
            episode_rows.append({
                "agent": name, "eval_run_id": run, "task_id": feedback["task_id"],
                "episode_result_id": episode, "passed": feedback["passed"],
                "paid_reward": feedback["paid_reward"], "step_count": feedback["step_count"],
                "actual_calls": len(calls), "failure_category": feedback["failure_category"],
                "end_reason": feedback["end_reason"],
                "tool_sequence": " | ".join(c["tool_name"] for c in calls),
            })
        frozen = subprocess.check_output(["git", "show", f"{BUILD}:{artifact}"])
        for run in runs:
            metadata = run.get("sandbox_metadata") or {}
            report["runs"].append({
                "agent": name, "eval_run_id": run["eval_run_id"],
                "phase": run["phase"], "status": run["status"],
                "is_included": run["is_included"], "score": run["validator_score"],
                "inference_total": run["inference_total"],
                "inference_failure_count": run["inference_failure_count"],
                "exit_code": metadata.get("exit_code"),
                "duration_seconds": metadata.get("duration_seconds"),
                "inference_cost_usd": metadata.get("inference_cost_usd"),
                "miner_inference_key_exhausted": metadata.get("_miner_inference_key_exhausted", False),
                **dict(per_run[run["eval_run_id"]]),
            })
        own_runs = [row for row in report["runs"] if row["agent"] == name]
        report["agents"][name] = {
            "artifact": artifact, "artifact_bytes": len(frozen),
            "artifact_sha256": hashlib.sha256(frozen).hexdigest(),
            "distinct_tasks": len(goals), "validator_runs": len(runs),
            "episode_observations": sum(categories.values()),
            "failure_categories": dict(categories), "end_reasons": dict(endings),
            "zero_step_episodes": zero_steps, "actual_tool_calls": dict(tools),
            "inference_total": sum(row["inference_total"] for row in own_runs),
            "inference_failure_count": sum(row["inference_failure_count"] for row in own_runs),
            "inference_cost_usd": sum(row["inference_cost_usd"] for row in own_runs),
        }
    assert len(episode_rows) == 180
    assert all(not row["passed"] and row["paid_reward"] == 0 for row in episode_rows)
    report["totals"] = {
        "episode_observations": len(episode_rows),
        "distinct_task_ids": len({row["task_id"] for row in episode_rows}),
        "passed": sum(row["passed"] for row in episode_rows),
        "zero_step_episodes": sum(row["step_count"] == 0 for row in episode_rows),
        "environment_calls": sum(row["actual_calls"] for row in episode_rows),
        "inference_total": sum(row["inference_total"] for row in report["runs"]),
        "inference_failure_count": sum(row["inference_failure_count"] for row in report["runs"]),
        "inference_cost_usd": sum(row["inference_cost_usd"] for row in report["runs"]),
    }
    (ROOT / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    with (ROOT / "episodes.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(episode_rows[0]))
        writer.writeheader()
        writer.writerows(episode_rows)
    with (ROOT / "runs.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(report["runs"][0]))
        writer.writeheader()
        writer.writerows(report["runs"])
    print(json.dumps({"totals": report["totals"], "agents": report["agents"]}, indent=2))


if __name__ == "__main__":
    main()
