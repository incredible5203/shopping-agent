"""Reconstruct named recovery-task exposure from released race rosters only.

No competitor code, hidden pack, model or network service is executed.
Run with --check to verify the saved deterministic result without writing.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = Path(__file__).with_name("competition-recovery-evidence.json")


def build():
    inputs = {}

    def load(relative):
        data = (ROOT / relative).read_bytes()
        inputs[relative] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        return json.loads(data)

    manifest = load("winners/manifest.json")
    taxonomy = load("winners/research/strategy-taxonomy.json")
    indexed = {row["race_id"]: row for row in taxonomy["races"]}
    groups = defaultdict(list)
    recovery_races = []
    for race in sorted(manifest["races"], key=lambda row: (row["suite_id"], row["race_number"])):
        if race["status"] != "RACE_COMPLETE":
            groups["cancelled"].append(race["race_id"])
            continue
        relative = "winners/research/race-progress/" + race["race_id"] + ".json"
        progress = load(relative)
        roster = [row for row in progress.get("problems", []) if row.get("race_id") == race["race_id"]]
        assert len({row["problem_id"] for row in roster}) == len(roster), relative
        counts = Counter(row.get("category", "unknown") for row in roster)
        assert dict(counts) == indexed[race["race_id"]]["family_counts"], relative
        if "recovery" in counts:
            group = "explicit_TF_recovery_family"
            recovery_races.append({
                "race_id": race["race_id"], "suite_id": race["suite_id"],
                "race_number": race["race_number"], "race_started_at": race.get("race_started_at"),
                "race_completed_at": race.get("race_completed_at"),
                "source": relative, "family_counts": dict(sorted(counts.items())),
                "recovery_slots": counts["recovery"], "task_slots": len(roster),
                "recovery_roster_share": counts["recovery"] / len(roster),
            })
        elif set(counts) == {"world"}:
            group = "opaque_world"
        elif set(counts) == {"composed"}:
            group = "opaque_composed"
        elif set(counts) <= {"Product", "Shop", "Voucher"}:
            group = "legacy_roster"
        else:
            group = "other"
        groups[group].append(race["race_id"])

    recovery_slots = sum(row["recovery_slots"] for row in recovery_races)
    task_slots = sum(row["task_slots"] for row in recovery_races)
    performance = load("winners/research/family-performance.json")
    examples = []
    for row in performance["records"]:
        family = row.get("families", {}).get("recovery")
        if family and (row["suite_id"], row["race_number"], row.get("agent_name")) in {
            (140, 1, "hioro"), (142, 1, "love"), (144, 10, "Destroyer")
        }:
            examples.append({key: row.get(key) for key in (
                "suite_id", "race_number", "race_id", "agent_name", "agent_version_id", "source", "identity_role"
            )} | {"recovery": family})
    return {
        "research_date": "2026-12-04",
        "snapshot_started_at_utc": manifest["snapshot_started_at_utc"],
        "scope": "The preserved December 3 race snapshot, not an estimate of every current or future race.",
        "completed_races": sum(len(rows) for key, rows in groups.items() if key != "cancelled"),
        "group_counts": {key: len(rows) for key, rows in sorted(groups.items())},
        "named_recovery_family": {
            "races": len(recovery_races), "recovery_race_task_slots": recovery_slots,
            "all_race_task_slots_in_these_races": task_slots,
            "pooled_roster_share": recovery_slots / task_slots,
            "denominator_note": "Race-task slots; repeated/related worlds and validator observations are not independent samples.",
            "races_detail": recovery_races,
        },
        "historical_selected_results": examples,
        "limits": [
            "A named recovery family is an exposed capability label, not a count of tool errors or genuine shopper revisions.",
            "world/composed/legacy labels do not establish the presence or absence of recovery requirements.",
            "Failure categories describe at most one reported failure, not every encountered event or successful recovery.",
            "Selected released agents are not all entrants and are not an ablation proving causal score gains.",
            "Historical partial rewards and current binary task grading must not be pooled as one success-rate metric.",
        ],
        "input_files": dict(sorted(inputs.items())),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    arguments = parser.parse_args()
    result = build()
    if arguments.check:
        assert json.loads(OUTPUT.read_text()) == result, "Saved recovery research differs from its inputs"
    else:
        OUTPUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"completed_races": result["completed_races"], "groups": result["group_counts"],
                      "recovery_slots": result["named_recovery_family"]["recovery_race_task_slots"],
                      "TF_task_slots": result["named_recovery_family"]["all_race_task_slots_in_these_races"]}))
