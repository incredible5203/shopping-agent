#!/usr/bin/env python3
"""Summarize public observations without reconstructing hidden grader labels."""
import hashlib
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
WINNERS = HERE.parents[1]
VERSION = "06b04862-d027-72e3-8000-e940138627b3"


def load(name):
    return json.loads((HERE / name).read_text())


problems = load("race33-problems.json")
tasks = defaultdict(list)
run_summaries = []
expected = set()
for group in problems["generated_results"]:
    items = group["items"]["items"]
    for item in items:
        tasks[item["item_id"]].append(item)
        expected.add(item["episode_result_id"])
    run_summaries.append({
        "eval_run_id": group["identity"]["eval_run_id"],
        "public_score": group["identity"]["score"],
        "distinct_task_count": len({item["item_id"] for item in items}),
        "observation_count": len(items),
        "verdict_counts": dict(Counter(item["verdict_status"] for item in items)),
        "paid_reward_sum": sum(item.get("paid_reward") or 0 for item in items),
        "mean_steps": statistics.mean(item["step_count"] for item in items),
        "detail_released": group["identity"]["detail_released"],
    })

feedback = {}
episode_runs = {item["episode_result_id"]: group["identity"]["eval_run_id"] for group in problems["generated_results"] for item in group["items"]["items"]}
for episode in sorted(expected):
    path = HERE / "feedback" / (episode + ".json")
    if path.exists():
        row = json.loads(path.read_text())
        if row.get("episode_result_id") != episode:
            raise ValueError("episode identity mismatch")
        feedback[episode] = row
if set(feedback) != expected:
    raise ValueError(f"released feedback incomplete: {len(feedback)}/{len(expected)}")

tool_calls, template_questions = Counter(), Counter()
questions_by_episode = Counter()
question_rows = []
for episode, row in feedback.items():
    for turn in row.get("interaction", []):
        for call in turn.get("calls", []):
            name = call["tool_name"]
            tool_calls[name] += 1
            # userSay is the actually observed message tool in this race's
            # public projection; this is a trace count, not a miner role table.
            if name == "userSay":
                strings = [value for value in call.get("args", {}).values() if isinstance(value, str)]
                question = " ".join(strings)
                is_property_question = (question.startswith("What ") or question.startswith("Which ")) and " would you like for " in question
                if is_property_question:
                    template_questions["What" if question.startswith("What ") else "Which"] += 1
                    questions_by_episode[episode] += 1
                question_rows.append({"episode_result_id": episode, "task_id": row["task_id"], "step": turn.get("step_index"), "question": question, "reply": call.get("observation"), "matches_property_question_template": is_property_question, "passed": row["passed"], "failure_category": row.get("failure_category")})

race = load("race33-details.json")
comparison = []
for qualifier in race["qualifiers"]:
    if str(qualifier.get("agent_name", "")).casefold() not in {"child", "ken", "reign", "k.mbappe"}:
        continue
    entry = next((entry for entry in qualifier.get("window", []) if entry["race_number"] == 33), {})
    comparison.append({key: qualifier.get(key) for key in ("agent_version_id", "agent_name", "version_number", "miner_hotkey", "race_score", "weighted_score", "race_rank") } | {"raw_window_rank": entry.get("rank")})

source = WINNERS / "research/raw-leaders" / VERSION / "agent.py"
metadata = json.loads((source.parent / "metadata.json").read_text())
source_sha = hashlib.sha256(source.read_bytes()).hexdigest()
if source_sha != "b4261eed9381afbdbf7db3f58e88300ebbea701e5bd0e53c9dd1e670c1d5e74c":
    raise ValueError("child source checksum mismatch")

illustrative_ids = [
    "68390ddf-8b81-45ac-a434-b8f09f4f5b5c",
    "c8a8c5fa-fb75-41e9-9d85-bbae84f9847d",
    "06e992f3-3cb8-435f-8f1d-0098467ea35c",
    "23f48bc2-2df4-4b0d-ac16-03a012173ca9",
    "790ccbc7-1119-4c49-a344-8c7d4941015c",
]
public_files = []
for path in sorted(HERE.rglob("*.json")):
    public_files.append({"path": str(path.relative_to(WINNERS)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size})

result = {
    "schema_version": "oro.child_hidden_needs_audit.v1",
    "as_of": "2026-12-03",
    "identity": metadata,
    "original_source": {"path": str(source.relative_to(WINNERS)), "sha256": source_sha, "bytes": source.stat().st_size, "source_executed": False},
    "claim_verdict": {
        "observed_question_planning_structure": "Supported: observed-key tables, generic feature ranking, per-item allocation, refusal handling and requirement-update paths exist in the effective static call graph; actual property-question calls and concrete replies appear in public traces.",
        "superior_hidden_need_detection_rate": "Not established: race requests are null, all task labels are world, and complete hidden-requirement labels/denominators are not public. Overall race score and needs_not_found failure counts are not conditional detection rates.",
        "causal_feature_effect": "Not established: no controlled ablation or same-setting evaluation of the question ranker was performed.",
        "learned_coefficients": "31 standardized linear feature coefficients are present; their training data, target labels, fitting procedure and held-out validation are not established by the public source/evidence.",
        "integration_recommendation": "Selectively and experimentally reimplement exact observed-key grounding, per-item question accounting, one-property refusal adaptation and independent requirement preservation. Do not copy fitted-looking coefficients, fixed widths, reserve borrowing or source parser assumptions.",
    },
    "static_call_path": ["agent_main:5347", "Kyo.run:5253", "Kyo.work:5288", "Kyo.ready_to_ask:2589", "Kyo.interview:2687", "Kyo.plan_message:3258", "Kyo.plan_labels:3261", "Kyo.plan_all:3164", "Kyo.hn_rank_all:3092", "_hn_order:553"],
    "source_limits": {
        "story_pointers": False, "model_items": 1, "hint_items": 3,
        "read_hints_active_condition": "STORY_POINTERS or MODEL_ITEMS < item_count < HINT_ITEMS; with source constants, separate read_hints is active for two-item episodes only.",
        "llm_top_key_override": "At most MODEL_FIRST=2 distinct property families from MODEL_DEPTH=4 ranked suggestions, only when item_count <= MODEL_ITEMS=1.",
        "uniform_feature_families": ["coverage", "distinct-value count", "entropy", "top-value concentration", "numeric-value fraction", "value length", "bundled-value fraction", "key word count", "request token overlap", "observed value in request", "related-key family", "feature ranks", "LLM rank and story flag"],
        "constant_feature_note": "cov_cat/cov_task and ent_cat/ent_task are computed from the same opened-record value lists in this source; they do not represent separately conditioned feasible-candidate populations.",
    },
    "race33": {
        "race_id": race["race"]["race_id"], "official_winner": race["race"]["winner_agent_name"],
        "same_race_comparison": comparison,
        "reign_present": any(str(q.get("agent_name", "")).casefold() == "reign" for q in race["qualifiers"]),
        "runs": run_summaries,
        "distinct_task_count": len(tasks), "validator_observation_count": sum(map(len, tasks.values())),
        "paired_task_outcomes": dict(Counter("both_pass" if all(item["verdict_status"] == "passed" for item in items) else "both_fail" if all(item["verdict_status"] == "failed" for item in items) else "split" for items in tasks.values())),
    },
    "public_feedback": {
        "complete": True, "episode_count": len(feedback),
        "null_query_count": sum(row.get("query") is None for row in feedback.values()),
        "families": dict(Counter(row.get("family") for row in feedback.values())),
        "verdict_counts": dict(Counter("passed" if row["passed"] else "failed" for row in feedback.values())),
        "failure_categories": dict(Counter(row.get("failure_category") for row in feedback.values() if not row["passed"])),
        "failure_categories_by_eval_run": {run["eval_run_id"]: dict(Counter(row.get("failure_category") for episode, row in feedback.items() if not row["passed"] and episode_runs[episode] == run["eval_run_id"])) for run in run_summaries},
        "end_reasons": dict(Counter(str(row.get("end_reason")) for row in feedback.values())),
        "termination_codes": dict(Counter(row.get("termination_code") for row in feedback.values())),
        "tool_call_counts": dict(tool_calls),
        "property_question_template_calls": sum(template_questions.values()),
        "property_question_template_breakdown": dict(template_questions),
        "episodes_with_property_question_template": len(questions_by_episode),
        "question_metric_limit": "Counts identify matching question text templates, not true hidden-requirement availability, discovery, correctness or conditional success.",
        "illustrative_question_observations": [row for row in question_rows if row["episode_result_id"] in illustrative_ids],
    },
    "all_public_runs": load("runs.json"),
    "conditional_hidden_need_detection": {"numerator": None, "denominator": None, "rate": None, "reason": "Hidden-needs ground-truth labels and full race requests are not exposed. A failed evaluator category describes a visible failure outcome, not the set of all episodes with hidden needs."},
    "public_files": public_files,
}
(WINNERS / "research/child-hidden-needs.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
print(json.dumps({"race33": result["race33"], "public_feedback": {key: value for key, value in result["public_feedback"].items() if key != "illustrative_question_observations"}}, ensure_ascii=False, indent=2))
