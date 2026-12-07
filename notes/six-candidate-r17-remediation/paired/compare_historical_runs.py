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
    return rawstore.load_trace(run / side / ("%04d.trace.json" % index))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("a")
    parser.add_argument("b")
    parser.add_argument("--output")
    parser.add_argument("--ignore-events", action="store_true", help="ignore env_events (runs from tracers with different marker formats)")
    args = parser.parse_args()
    compare.IGNORE_EVENTS = args.ignore_events
    runs = [Path(args.a), Path(args.b)]
    reports = [json.loads((run / "comparison.json").read_text()) for run in runs]
    # R17: match invocations by (script, argv, env) because inventory indexes can shift between runs.
    key = lambda row: (row["script"], tuple(row["arguments"]), json.dumps(row.get("environment", {}), sort_keys=True))
    by_key = [{key(row): row for row in report["records"]} for report in reports]
    common_keys = sorted(set(by_key[0]) & set(by_key[1]))
    records = [{index: by_key[side][k] for index, k in enumerate(common_keys)} for side in (0, 1)]
    common = list(range(len(common_keys)))
    summary = {side: Counter() for side in ("control", "current")}
    differences = []
    for index in common:
        # R17: control-only runs (--control-only) have no current side; compare the sides both runs executed.
        for side in [s for s in ("control", "current") if s in records[0][index]["sides"] and s in records[1][index]["sides"]]:
            ra, rb = records[0][index]["sides"][side], records[1][index]["sides"][side]
            ta, tb = trace(runs[0], side, records[0][index]["index"]), trace(runs[1], side, records[1][index]["index"])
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
    result = {"runs": [str(run) for run in runs], "common_invocations": len(common), "ignore_events": args.ignore_events,
              "only_in_a": sorted(" ".join([k[0], *k[1]]) for k in set(by_key[0]) - set(by_key[1])),
              "only_in_b": sorted(" ".join([k[0], *k[1]]) for k in set(by_key[1]) - set(by_key[0])),
              "summary": {side: dict(value) for side, value in summary.items()}, "differences": differences}
    if args.output:
        with open(args.output, "x", encoding="utf-8") as handle:
            json.dump(result, handle, indent=1, sort_keys=True)
            handle.write("\n")
    print(json.dumps({key: result[key] for key in ("common_invocations", "summary")}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
