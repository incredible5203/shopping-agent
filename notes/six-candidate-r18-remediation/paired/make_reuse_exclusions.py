"""Write control-reuse-exclusions.json: drivers whose control side was not reproducible in the R18 null runs.

A driver is excluded from control reuse (its control side always runs fresh) if,
in any R18 null run, either side timed out or had an incomplete trace, or if a
cross-run determinism comparison of null runs found any non-identical row for it.
Script-level (all argv/env sets of the driver), which is conservative.
R18: one paired null run (historical-null-1, control and current both 55cb2d77)
and the cross-run comparison of its control side with the control-only result
set (determinism-historical-null-1-vs-control-results.json).
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
NULL_RUNS = ["historical-null-1"]
DETERMINISM = ["determinism-historical-null-1-vs-control-results.json"]


def main():
    out = HERE / "control-reuse-exclusions.json"
    scripts = {}
    for run in NULL_RUNS:
        for record in json.loads((HERE / run / "comparison.json").read_text())["records"]:
            sides = record["sides"].values()
            if record["category"] == "timeout_or_incomplete_trace_context" or any(
                    s["timed_out"] or (s["episodes"] and s["trace_status"] != "complete") for s in sides):
                scripts.setdefault(record["script"], set()).add(run + ": timeout or incomplete trace (" + record["category"] + ")")
    for name in DETERMINISM:
        for row in json.loads((HERE / name).read_text())["differences"]:
            scripts.setdefault(row["script"], set()).add(name + ": " + row["category"])
    document = {"scope": __doc__, "null_runs": NULL_RUNS, "determinism_reports": DETERMINISM,
                "scripts": {script: sorted(reasons) for script, reasons in sorted(scripts.items())}}
    with out.open("x") as handle:
        json.dump(document, handle, indent=1, sort_keys=True)
        handle.write("\n")
    print(json.dumps({"excluded_scripts": len(scripts)}))


if __name__ == "__main__":
    main()
