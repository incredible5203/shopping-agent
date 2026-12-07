"""Extract the public released zero-score evidence into tests/r16_live_data.json.

Read-only over notes/submissions/primary-v19-4520891/zero-score-analysis/raw.
Every source file used is recorded with its repository path and SHA-256, so the
test data can be verified against the immutable released records. Nothing here
is invented: goals, tool names, argument names, observation payloads, shopper
replies, termination codes and run metadata are copied verbatim. Episodes with
no environment interaction are summarized by count only (they carry no call).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "notes/submissions/primary-v19-4520891/zero-score-analysis/raw"
OUTPUT = ROOT / "tests/r16_live_data.json"
AGENTS = {"free": "S0 v19 (submitted 4520891)", "win": "M0 v19 (submitted 4520891)", "mind": "X0 v19 (submitted 4520891)"}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return str(path.relative_to(ROOT))


def main():
    provenance, goals, episodes, zero_step, runs, surface = [], {}, [], {}, {}, {}
    for agent in AGENTS:
        problems = RAW / agent / "problems.json"
        provenance.append({"path": rel(problems), "sha256": sha(problems)})
        for task in json.loads(problems.read_text())["response"]["qualifying_tasks"]:
            previous = goals.setdefault(task["task_id"], task["goal_text"])
            assert previous == task["goal_text"], "goal text differs between released agents"
        run_file = RAW / agent / "runs.json"
        provenance.append({"path": rel(run_file), "sha256": sha(run_file)})
        runs[agent] = [{key: row.get(key) for key in ("eval_run_id", "phase", "status", "validator_score", "inference_total",
                                                       "inference_failure_count")}
                       | {"sandbox_metadata": row.get("sandbox_metadata")}
                       for row in json.loads(run_file.read_text())["response"]]
        zero_step[agent] = 0
        for feedback in sorted((RAW / agent / "feedback").glob("*.json")):
            provenance.append({"path": rel(feedback), "sha256": sha(feedback)})
            response = json.loads(feedback.read_text())["response"]
            interaction = response.get("interaction") or []
            calls = [call for step in interaction for call in step.get("calls") or []]
            if not calls:
                zero_step[agent] += 1
                continue
            for call in calls:
                row = surface.setdefault(call["tool_name"], {"arg_sets": [], "observation_keys": []})
                args, keys = sorted(call["args"]), sorted(call["observation"]) if isinstance(call["observation"], dict) else []
                if args not in row["arg_sets"]:
                    row["arg_sets"].append(args)
                if keys not in row["observation_keys"]:
                    row["observation_keys"].append(keys)
            episodes.append({
                "episode_result_id": response["episode_result_id"], "agent": agent, "task_id": response["task_id"],
                "termination_code": response.get("termination_code"), "end_reason": response.get("end_reason"),
                "failure_category": response.get("failure_category"), "step_count": response.get("step_count"),
                "steps": [{"step_index": step.get("step_index"), "message": step.get("message"),
                           "shopper_message": step.get("shopper_message"),
                           "calls": [{key: call.get(key) for key in ("tool_name", "args", "observation", "done", "error_code")}
                                     for call in step.get("calls") or []]} for step in interaction],
            })
    data = {
        "scope": ("Verbatim public released evidence for the three submitted v19 primaries (4520891): 30 qualifying goals, "
                  "every released environment interaction, zero-step counts and run metadata. Tool descriptions, terminal "
                  "tools, bootstrap layout and model responses were NOT released and are not present here."),
        "agents": AGENTS, "goals": [{"task_id": key, "goal_text": goals[key]} for key in sorted(goals)],
        "released_surface": surface, "episodes": episodes, "zero_step_episodes": zero_step, "runs": runs,
        "provenance": provenance,
    }
    with OUTPUT.open("x") as handle:
        json.dump(data, handle, indent=1, sort_keys=True, ensure_ascii=False)
        handle.write("\n")
    print(json.dumps({"goals": len(goals), "episodes_with_calls": len(episodes), "zero_step": zero_step,
                      "sources": len(provenance), "bytes": OUTPUT.stat().st_size}))


if __name__ == "__main__":
    main()
