"""Summarize a run_paired_historical.py output for adjudication and runnability.

Usage: python3 analyze_historical.py RUN_DIR [--output FILE]

* Fidelity: compares the CONTROL tree's process outcome per (script, arguments)
  with R14's archived historical-replay-final-3 outcome for the same driver.
  R14 executed the same v18/v16 candidate bytes in the real repository, so a
  divergence indicates a paired-tree execution artifact, unless explained by
  timing (timeouts) or a driver absent from R14.
* Runnability: groups invocations that do not complete in the control tree by
  process outcome and the first characteristic error line (missing fixture,
  version pin assertion, arguments/context, blocked effect, execution error).
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
import sys
sys.path.insert(0, str(HERE))
import rawstore
R14 = HERE.parents[1] / "six-candidate-r14-remediation/historical-replay-final-3"


def first_error(run: Path, side: str, index: int) -> str:
    text = rawstore.read_text(run / side / ("%04d.stderr" % index))
    text += rawstore.read_text(run / side / ("%04d.stdout" % index))
    lines = [line.strip() for line in text.splitlines() if re.match(r"^\s*[A-Za-z_.]*(Error|Exception|Exit)\b|^\s*[A-Za-z_.]+Error:", line)]
    line = lines[-1] if lines else ""
    line = re.sub(r"/tmp/\S+", "<tmp>", line)
    line = re.sub(r"/work/\S+", "<path>", line)
    return line[:220]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run")
    parser.add_argument("--output")
    args = parser.parse_args()
    run = Path(args.run)
    report = json.loads((run / "comparison.json").read_text())
    r14 = json.loads((R14 / "replay.json").read_text())
    old = {(row["script"], tuple(row["arguments"])): row["outcome"] for row in r14["records"]}
    fidelity = Counter()
    divergent = []
    blocked = defaultdict(list)
    for row in report["records"]:
        key = (row["script"], tuple(row["arguments"]))
        control = row["sides"]["control"]["process_outcome"]
        if key not in old:
            fidelity["not_in_r14_inventory"] += 1
        elif old[key] == control:
            fidelity["same_as_r14"] += 1
        elif "bounded_timeout" in (old[key], control):
            fidelity["timeout_in_one_of_r14_or_control"] += 1
            divergent.append({"index": row["index"], "script": row["script"], "arguments": row["arguments"],
                              "r14": old[key], "control": control, "timing": True})
        else:
            fidelity["divergent"] += 1
            divergent.append({"index": row["index"], "script": row["script"], "arguments": row["arguments"],
                              "r14": old[key], "control": control, "control_error": first_error(run, "control", row["index"])})
        if control != "process_completed":
            reason = first_error(run, "control", row["index"]) if control != "bounded_timeout" else "bounded timeout"
            blocked[control].append({"index": row["index"], "script": row["script"], "arguments": row["arguments"],
                                     "traced": row["traced"], "reason": reason})
    reasons = {outcome: dict(Counter(re.sub(r"'[^']*'|\"[^\"]*\"", "'…'", item["reason"]) for item in items).most_common(25))
               for outcome, items in blocked.items()}
    result = {"run": str(run), "fidelity_vs_r14_control_outcomes": dict(fidelity), "divergent": divergent,
              "not_completed_in_control": {k: len(v) for k, v in blocked.items()},
              "not_completed_reasons": reasons, "not_completed": blocked}
    if args.output:
        with open(args.output, "x", encoding="utf-8") as handle:
            json.dump(result, handle, indent=1, sort_keys=True)
            handle.write("\n")
    print(json.dumps({k: result[k] for k in ("fidelity_vs_r14_control_outcomes", "not_completed_in_control", "not_completed_reasons")},
                     indent=1, sort_keys=True))
    for row in divergent[:40]:
        print(json.dumps(row))


if __name__ == "__main__":
    main()
