#!/usr/bin/env python3
"""Read existing evidence only; never import or execute a miner or runtime.

Run from any directory. The JSON written to stdout uses RFC 6901-style pointers
and hashes the exact inputs so the selected timing evidence is reproducible.
No network, inference, third-party packages, or archived source execution.
"""

import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
PUBLIC = ROOT / "public/oro"
PRIVATE = ROOT / "private/oro"
REIGN = PRIVATE / "winners/agents/06b105ae-7172-74b7-8000-55560959112a/feedback"
CHILD = PRIVATE / "winners/research/child-public/feedback"


def reference(path):
    return {"path": str(path.relative_to(ROOT)),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def public_fixture(path):
    episode = load(path)["episode"]
    selected = []
    for index, row in enumerate(episode["ledger"]):
        if row.get("kind") in {"harness_event", "user_message"}:
            selected.append({"json_pointer": f"/episode/ledger/{index}", **row})
    simulator = []
    for index, trace in enumerate(episode["call_trace"]):
        for exchange_index, exchange in enumerate((trace.get("simulator") or {}).get("exchanges", [])):
            system = exchange["messages"][0]["content"]
            marker = system.find("Scenario facts")
            simulator.append({
                "json_pointer": f"/episode/call_trace/{index}/simulator/exchanges/{exchange_index}",
                "turn": trace["request"]["turn"],
                "delivered_user_message": trace["response"].get("user_message"),
                "simulator_draft": exchange.get("response"),
                "postmortem_scenario_facts": system[marker:] if marker >= 0 else None,
            })
    actions = [{"turn": row.get("turn"), "seq": row.get("seq"), "action": row["payload"]}
               for row in episode["ledger"] if row.get("kind") == "model_action"]
    return {**reference(path),
            "task_id": episode["task_id"], "session_id": episode["session_id"],
            "evaluation_run_id": episode["evaluation_run_id"], "provenance": episode["provenance"],
            "initial_query_pointer": "/episode/bootstrap/policy_view/query",
            "initial_query": episode["bootstrap"]["policy_view"]["query"],
            "selected_ledger": selected, "actions": actions, "simulator_comparison": simulator}


def feedback_example(path):
    episode = load(path)
    messages = []
    refusals = []
    for index, step in enumerate(episode.get("interaction", [])):
        if step.get("shopper_message") is not None:
            messages.append({"json_pointer": f"/interaction/{index}/shopper_message",
                             "step_index": step["step_index"], "agent_message": step.get("message"),
                             "shopper_message": step["shopper_message"]})
        for call_index, call in enumerate(step.get("calls", [])):
            observation = call.get("observation")
            if isinstance(observation, dict) and "refusal" in observation:
                next_step = episode["interaction"][index + 1] if index + 1 < len(episode["interaction"]) else None
                refusals.append({"json_pointer": f"/interaction/{index}/calls/{call_index}",
                                 "step_index": step["step_index"], "call": call,
                                 "next_step_calls": next_step.get("calls", []) if next_step else []})
    return {**reference(path), "episode_result_id": episode["episode_result_id"],
            "task_id": episode["task_id"], "phase": episode.get("phase"), "query": episode.get("query"),
            "delivered_messages": messages, "refusal_calls": refusals}


def corpus_counts(folder):
    counts = Counter()
    task_ids = set()
    for path in sorted(folder.glob("*.json")):
        episode = load(path)
        counts["episodes"] += 1
        counts["query_null"] += episode.get("query") is None
        counts["phase_" + str(episode.get("phase"))] += 1
        task_ids.add(episode.get("task_id"))
        for step in episode.get("interaction", []):
            counts["delivered_shopper_messages"] += step.get("shopper_message") is not None
            for call in step.get("calls", []):
                observation = call.get("observation")
                counts["calls_with_literal_refusal_field"] += isinstance(observation, dict) and "refusal" in observation
    counts["distinct_task_ids"] = len(task_ids)
    return dict(sorted(counts.items()))


source_paths = [
    PUBLIC / "README.md", PUBLIC / "subnet/validator/session_registry.py",
    PUBLIC / "src/agent/environment_agent.py", PUBLIC / "trajectory-viewer/README.md",
    PUBLIC / "docker/validator/pyproject.toml", PUBLIC / "data/local-test/env-pack.tar.gz",
    PRIVATE / "winners/fetch_reign_feedback.py",
    PRIVATE / "winners/research/child-public/collect_feedback.py",
]
examples = [
    REIGN / "28149fcc-e67b-427d-8ba2-6786fcf36959.json",
    REIGN / "67d0efae-c172-44da-bbbc-e1e0d1f7b709.json",
    CHILD / "65db951d-140d-44c2-8900-07c1d7517819.json",
    CHILD / "4027dd4f-a503-4e2a-b99f-ce8b498a7511.json",
]
result = {
    "schema": "oro.local.requirement_timing_evidence.v1",
    "scope": "Existing public fixtures and released real feedback, read as data only.",
    "source_files": [reference(path) for path in source_paths],
    "corpus_counts": {"REIGN": corpus_counts(REIGN), "child-public": corpus_counts(CHILD)},
    "public_fixtures": [public_fixture(path) for path in sorted((PUBLIC / "trajectory-viewer/tests/fixtures/oro-episodes").glob("*.json"))],
    "feedback_examples": [feedback_example(path) for path in examples],
    "detailed_raw_scan": reference(Path(__file__).with_name("raw-feedback-timing-scan.json")),
    "limits": [
        "A null feedback query does not prove that the agent's original request was empty.",
        "Later property disclosure does not establish hidden versus initially explicit versus newly introduced status without an initial request.",
        "Explicit refusal-field counts omit repeated copies later delivered under opaque renamed wrapper fields.",
        "Raw revision utterances establish delivered language, not an independently verified sealed-state transition.",
        "A simulator draft is distinct from the user_message actually delivered by the harness.",
        "No generator, runtime, network, inference, or archived miner was executed.",
    ],
}
print(json.dumps(result, indent=2, ensure_ascii=False))
