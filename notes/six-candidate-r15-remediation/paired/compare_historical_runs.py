"""Compare two run_paired_historical.py outputs side by side (determinism check).

Usage: python3 compare_historical_runs.py RUN_A RUN_B [--output FILE]
For every invocation present in both runs and for each side (control, current),
compares the process outcome and the traced episodes with compare.py's
categories. Invocations that timed out or have incomplete traces in either run
are reported separately as timing-dependent, never as identical.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare
import rawstore


def trace(run: Path, side: str, index: int):
    text = rawstore.read_text(run / side / ("%04d.trace.json" % index), errors="strict")
    return json.loads(text.splitlines()[0]) if text.strip() else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("a")
    parser.add_argument("b")
    parser.add_argument("--output")
    args = parser.parse_args()
    runs = [Path(args.a), Path(args.b)]
    reports = [json.loads((run / "comparison.json").read_text()) for run in runs]
    records = [{row["index"]: row for row in report["records"]} for report in reports]
    common = sorted(set(records[0]) & set(records[1]))
    summary = {side: Counter() for side in ("control", "current")}
    differences = []
    for index in common:
        for side in ("control", "current"):
            ra, rb = records[0][index]["sides"][side], records[1][index]["sides"][side]
            ta, tb = trace(runs[0], side, index), trace(runs[1], side, index)
            if ra["timed_out"] or rb["timed_out"] or (ta or {}).get("status") != "complete" or (tb or {}).get("status") != "complete":
                category = "timing_dependent_timeout_or_incomplete"
                if ra["process_outcome"] == rb["process_outcome"] and ta and tb and ta["episodes"] == tb["episodes"]:
                    category = "timeout_both_runs_same_partial_record"
            elif ra["process_outcome"] != rb["process_outcome"]:
                category = "process_outcome_differs"
            else:
                key = "h"
                node_summary, changed = compare.compare_nodes(
                    {key: {"outcome": None, "failure_text": None, "episodes": ta["episodes"]}},
                    {key: {"outcome": None, "failure_text": None, "episodes": tb["episodes"]}}, ("run_a", "run_b"))
                category = "identical" if not changed else "episodes_differ"
                if changed:
                    differences.append({"index": index, "side": side, "script": records[0][index]["script"],
                                        "detail": changed[key]})
            summary[side][category] += 1
            if category in ("process_outcome_differs", "timing_dependent_timeout_or_incomplete"):
                differences.append({"index": index, "side": side, "script": records[0][index]["script"],
                                    "category": category,
                                    "outcomes": [ra["process_outcome"], rb["process_outcome"]],
                                    "elapsed": [ra["elapsed_seconds"], rb["elapsed_seconds"]]})
    result = {"runs": [str(run) for run in runs], "common_invocations": len(common),
              "summary": {side: dict(value) for side, value in summary.items()}, "differences": differences}
    if args.output:
        with open(args.output, "x", encoding="utf-8") as handle:
            json.dump(result, handle, indent=1, sort_keys=True)
            handle.write("\n")
    print(json.dumps({key: result[key] for key in ("common_invocations", "summary")}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
