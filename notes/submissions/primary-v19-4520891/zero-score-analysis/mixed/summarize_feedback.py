"""Summarize preserved public feedback without making network/model calls."""

import collections
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
RAW = HERE.parent / "raw" / "mind"
problems = json.loads((RAW / "problems.json").read_text())["response"]
index = {item["episode_result_id"]: run["identity"]["eval_run_id"] for run in problems["generated_results"] for item in run["items"]["items"]}
runs = {run["eval_run_id"]: run for run in json.loads((RAW / "runs.json").read_text())["response"]}
summaries = {}
for path in sorted((RAW / "feedback").glob("*.json")):
    value = json.loads(path.read_text())["response"]
    run_id = index[value["episode_result_id"]]
    current = summaries.setdefault(run_id, {"episodes": 0, "passed": 0, "zero_step_episodes": 0, "environment_steps": 0, "failure_categories": collections.Counter(), "end_reasons": collections.Counter(), "termination_codes": collections.Counter(), "tools": collections.Counter(), "repeated_exact_tool_arguments": 0, "questions": []})
    current["episodes"] += 1
    current["passed"] += value["passed"] is True
    current["zero_step_episodes"] += value["step_count"] == 0
    current["environment_steps"] += value["step_count"]
    current["failure_categories"][value["failure_category"]] += 1
    current["end_reasons"][value["end_reason"]] += 1
    current["termination_codes"][value["termination_code"]] += 1
    actions = collections.Counter()
    for turn in value["interaction"]:
        for call in turn.get("calls") or []:
            current["tools"][call["tool_name"]] += 1
            actions[call["tool_name"], json.dumps(call["args"], sort_keys=True)] += 1
        if turn.get("message"):
            current["questions"].append({"episode_result_id": value["episode_result_id"], "step_index": turn["step_index"], "question": turn["message"], "answer": turn.get("shopper_message")})
    current["repeated_exact_tool_arguments"] += sum(count - 1 for count in actions.values() if count > 1)
for run_id, current in summaries.items():
    current["run_metadata"] = {key: runs[run_id][key] for key in ("validator_score", "inference_total", "inference_failure_count", "sandbox_metadata")}
assert sum(row["episodes"] for row in summaries.values()) == 60
assert sum(row["environment_steps"] for row in summaries.values()) == 200
print(json.dumps({"scope": "Two public qualifying runs of mind primary v19, 30 tasks each; not alternate or later source results.", "runs": summaries, "qualifications": ["Exact repeated arguments do not alone prove waste: some rereads may be required freshness checks.", "The released feedback query is null, but problems.json.response.qualifying_tasks[].goal_text supplies all 30 published initial shopper goals. Exact bootstrap/tool schemas and live planner responses are not supplied.", "The published search_call_count is zero despite explicit find_goods calls. Tool-level interactions supply the search totals here."]}, indent=2, ensure_ascii=False))
