"""Summarize an R16 run_paired_historical.py output for fidelity and runnability.

Usage: python3 analyze_historical.py RUN_DIR [--reference REF_RUN --reference-side current] [--output FILE]

* Fidelity: for every (script, arguments) present in both runs, compares this
  run's CONTROL side with a reference run side: process outcome and every traced
  episode (compare.py categories). Default reference: R16
  R17 release-historical-4/current, which executed b7662893 (sources = 55cb2d77, the R18 control bytes). Timeouts are reported separately.
* Runnability: groups invocations that do not complete in the control tree by
  process outcome and characteristic error line.
Adapted from the R15 analyzer (which used R14 process outcomes only).
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compare
import rawstore

# R18: R17 release-historical-4 executed current = b7662893, whose six sources are the R18 control bytes (55cb2d77).
DEFAULT_REFERENCE = HERE.parents[1] / "six-candidate-r17-remediation/paired/release-historical-4"


def first_error(run: Path, side: str, index: int) -> str:
    text = rawstore.read_text(run / side / ("%04d.stderr" % index)) + rawstore.read_text(run / side / ("%04d.stdout" % index))
    lines = [line.strip() for line in text.splitlines() if re.match(r"^\s*[A-Za-z_.]*(Error|Exception|Exit)\b|^\s*[A-Za-z_.]+Error:", line)]
    line = lines[-1] if lines else ""
    return re.sub(r"/work/\S+", "<path>", re.sub(r"/tmp/\S+", "<tmp>", line))[:220]


def episodes(run: Path, side: str, index: int):
    data = rawstore.load_trace(run / side / ("%04d.trace.json" % index))
    return data["episodes"] if data else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run")
    parser.add_argument("--reference", default=str(DEFAULT_REFERENCE))
    parser.add_argument("--reference-side", default="current")
    parser.add_argument("--output")
    args = parser.parse_args()
    run, reference = Path(args.run), Path(args.reference)
    report = json.loads((run / "comparison.json").read_text())
    ref = json.loads((reference / "comparison.json").read_text())
    ref_rows = {(row["script"], tuple(row["arguments"])): row for row in ref["records"]}
    fidelity, divergent = Counter(), []
    blocked = defaultdict(list)
    for row in report["records"]:
        key = (row["script"], tuple(row["arguments"]))
        control = row["sides"]["control"]
        other = ref_rows.get(key)
        if other is None:
            fidelity["not_in_reference"] += 1
        else:
            theirs = other["sides"][args.reference_side]
            if control["timed_out"] or theirs["timed_out"]:
                fidelity["timeout_in_either"] += 1
            elif control["process_outcome"] != theirs["process_outcome"]:
                fidelity["process_outcome_differs"] += 1
                divergent.append({"index": row["index"], "script": row["script"], "arguments": row["arguments"],
                                  "reference": theirs["process_outcome"], "control": control["process_outcome"],
                                  "control_error": first_error(run, "control", row["index"])})
            else:
                mine, ours = episodes(run, "control", row["index"]), episodes(reference, args.reference_side, other["index"])
                if ours is not None and mine is not None and not any("env_events" in e for e in ours):
                    # R17 adds env_events; earlier tracers did not record them.
                    mine = [{k: v for k, v in e.items() if k != "env_events"} for e in mine]
                if (mine is None) != (ours is None):
                    fidelity["trace_presence_differs"] += 1
                    divergent.append({"index": row["index"], "script": row["script"], "trace_presence": [mine is not None, ours is not None]})
                elif mine is None:
                    fidelity["same_outcome_untraced"] += 1
                else:
                    key_ = "h"
                    _, changed = compare.compare_nodes({key_: {"outcome": None, "failure_text": None, "episodes": ours}},
                                                       {key_: {"outcome": None, "failure_text": None, "episodes": mine}},
                                                       ("reference", "control"))
                    if changed:
                        fidelity["episodes_differ"] += 1
                        divergent.append({"index": row["index"], "script": row["script"], "arguments": row["arguments"],
                                          "episode_categories": changed[key_].get("episode_categories")})
                    else:
                        fidelity["same_outcome_and_episodes"] += 1
        if control["process_outcome"] != "process_completed":
            reason = "bounded timeout" if control["process_outcome"] == "bounded_timeout" else first_error(run, "control", row["index"])
            blocked[control["process_outcome"]].append({"index": row["index"], "script": row["script"], "arguments": row["arguments"],
                                                        "traced": row["traced"], "reason": reason})
    reasons = {outcome: dict(Counter(re.sub(r"'[^']*'|\"[^\"]*\"", "'…'", item["reason"]) for item in items).most_common(25))
               for outcome, items in blocked.items()}
    result = {"run": str(run), "reference": str(reference), "reference_side": args.reference_side,
              "fidelity": dict(fidelity), "divergent": divergent,
              "not_completed_in_control": {k: len(v) for k, v in blocked.items()},
              "not_completed_reasons": reasons, "not_completed": blocked}
    if args.output:
        with open(args.output, "x", encoding="utf-8") as handle:
            json.dump(result, handle, indent=1, sort_keys=True)
            handle.write("\n")
    print(json.dumps({k: result[k] for k in ("fidelity", "not_completed_in_control")}, indent=1, sort_keys=True))
    for row in divergent[:40]:
        print(json.dumps(row))


if __name__ == "__main__":
    main()
