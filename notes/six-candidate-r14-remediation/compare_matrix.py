"""Summarize paired all-attempt completion and jointly correct resource use."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent
OWNERS = dict(zip(("C1", "C2", "C3", "C4", "C5", "C6"), ("S0", "S1", "M0", "M1", "X0", "X1")))


def mean(rows, name):
    return statistics.mean(row[name] for row in rows) if rows else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("common", type=Path)
    parser.add_argument("final", type=Path)
    parser.add_argument("--output-name", default="matrix-comparison")
    args = parser.parse_args()
    assert args.output_name.replace("-", "").replace("_", "").isalnum()
    output = HERE / (args.output_name + ".json")
    table = HERE / (args.output_name + ".csv")
    if output.exists() or table.exists():
        raise SystemExit("Refusing to overwrite an existing comparison")
    common = json.loads(args.common.read_text())["results"]
    final = json.loads(args.final.read_text())["results"]
    assert len(common) == len(final) == 576
    index = {(r["candidate"], r["case"]): r for r in common}
    assert len(index) == 576
    assert set(index) == {(r["candidate"], r["case"]) for r in final}
    cells = []
    for candidate in ("S0", "S1", "M0", "M1", "X0", "X1"):
        for cohort, owner in OWNERS.items():
            after = [r for r in final if r["candidate"] == candidate and r["cohort"] == cohort]
            before = [index[candidate, r["case"]] for r in after]
            assert all(a["query"] == b["query"] for a, b in zip(after, before))
            jointly = [(a, b) for a, b in zip(after, before) if a["correct_completion"] and b["correct_completion"]]
            gains = [a["case"] for a, b in zip(after, before) if a["correct_completion"] and not b["correct_completion"]]
            losses = [a["case"] for a, b in zip(after, before) if b["correct_completion"] and not a["correct_completion"]]
            cell = {"candidate": candidate, "cohort": cohort, "primary_owner": owner,
                    "decision_owner": after[0]["decision_owner"], "attempts": len(after),
                    "common_correct": sum(r["correct_completion"] for r in before),
                    "final_correct": sum(r["correct_completion"] for r in after),
                    "gained_completions": gains, "lost_completions": losses, "jointly_correct": len(jointly)}
            for metric in ("steps", "questions", "reads", "quotes", "inference_calls"):
                cell["joint_mean_common_" + metric] = mean([b for a, b in jointly], metric)
                cell["joint_mean_final_" + metric] = mean([a for a, b in jointly], metric)
            cells.append(cell)
    report = {"scope": "Development protocol diagnostic; MIXED action-conditioned; not a native six-way leaderboard or official score.",
              "inputs": [{"path": str(p), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in (args.common, args.final)],
              "cells": cells}
    output.write_text(json.dumps(report, indent=2) + "\n")
    with table.open("x", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(cells[0]))
        writer.writeheader()
        writer.writerows(cells)
    print(json.dumps({"cells": len(cells), "executions_per_checkpoint": len(final), "output": str(output)}))


if __name__ == "__main__":
    main()
