#!/usr/bin/env python3
"""Download only public, already-released REIGN race-42 feedback projections."""
import json
import gzip
import time
from collections import Counter, defaultdict
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
VERSION = "06b105ae-7172-74b7-8000-55560959112a"


def main():
    data = json.loads((ROOT / "raw/current-winner-race42-problems.json").read_text())
    folder = ROOT / "agents" / VERSION / "feedback"
    folder.mkdir(exist_ok=True)
    rows = []
    expected_ids = set()
    errors = []
    for group in data["generated_results"]:
        if not group["identity"].get("detail_released"):
            continue
        for item in group["items"]["items"]:
            episode = item.get("episode_result_id")
            if not episode:
                continue
            expected_ids.add(episode)
            path = folder / (episode + ".json")
            if not path.exists():
                try:
                    request = Request(f"https://api.oroagents.com/v1/public/episode-results/{episode}/feedback", headers={"Accept-Encoding": "gzip"})
                    with urlopen(request, timeout=40) as response:
                        payload = response.read()
                        if response.headers.get("Content-Encoding") == "gzip":
                            payload = gzip.decompress(payload)
                        feedback = json.loads(payload)
                    path.write_text(json.dumps(feedback, indent=2) + "\n")
                except HTTPError as error:
                    print(episode, "unavailable", error.code, flush=True)
                    errors.append({"episode_result_id": episode, "http_status": error.code})
                    time.sleep(1.0)
                    continue
                # Leave headroom for the concurrent winner-code downloader.
                time.sleep(.95 if (ROOT / "manifest.json").exists() else 2.6)
            feedback = json.loads(path.read_text())
            rows.append({"item_id": item["item_id"], "episode_result_id": episode, "validator_hotkey": item["validator_hotkey"], "verdict_status": item["verdict_status"], "paid_reward": item["paid_reward"], "step_count": item["step_count"], "feedback": feedback})
            print(len(rows), episode, item["verdict_status"], str(feedback)[:220], flush=True)
    by_validator = defaultdict(list)
    by_task = defaultdict(list)
    tool_calls = Counter()
    for row in rows:
        by_validator[row["validator_hotkey"]].append(row)
        by_task[row["item_id"]].append(row)
        for turn in row["feedback"].get("interaction", []):
            tool_calls.update(call["tool_name"] for call in turn.get("calls", []))
    summary = {
        "agent_version_id": VERSION, "race_id": "39da7c12-ca80-48b6-a568-b171288f3f25",
        "public_feedback_only": True, "episode_count": len(rows), "expected_episode_count": len(expected_ids),
        "complete": {r["episode_result_id"] for r in rows} == expected_ids,
        "errors": errors,
        "verdict_counts": dict(Counter(r["verdict_status"] for r in rows)),
        "failure_categories": dict(Counter(r["feedback"].get("failure_category") for r in rows if r["verdict_status"] == "failed")),
        "tool_call_counts": dict(tool_calls),
        "distinct_task_count": len(by_task),
        "paired_task_outcomes": dict(Counter("all_pass" if all(r["verdict_status"] == "passed" for r in group) else "all_fail" if all(r["verdict_status"] == "failed" for r in group) else "split" for group in by_task.values())),
        "validators": {key: {"episodes": len(group), "passed": sum(r["verdict_status"] == "passed" for r in group), "mean_paid_reward": sum(r["paid_reward"] for r in group) / len(group)} for key, group in by_validator.items()},
        "items": rows,
    }
    (folder.parent / "feedback-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("Complete", len(rows), summary["verdict_counts"], flush=True)
    if not summary["complete"]:
        raise RuntimeError("Feedback archive incomplete; errors were recorded and can be retried")


if __name__ == "__main__":
    main()
