"""Independent scripted boundary twins; no original probe writer is executed."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "notes/wesley-six-candidate-r4-assessment/mixed"))
import probe as P


def source_record(path):
    payload = path.read_bytes()
    return {"path": str(path.relative_to(ROOT)), "bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest()}


def main(label, artifacts, require_safe):
    assert re.fullmatch(r"[a-z0-9_-]+", label)
    directory = OUT / "boundary-audit"
    directory.mkdir(exist_ok=True)
    destination = directory / (label + ".json")
    assert not destination.exists(), "Preserve the previous audit before rerunning."
    targets = P.TARGETS["artifact" if artifacts else "source"]
    before = [source_record(path) for path in targets.values()]
    cases = [
        ("approve", "Count me in.", True),
        ("approve", "Okay, sounds like a good plan.", True),
        ("approve", "Yes, glad to proceed.", True),
        ("approve", "Go on then, grab it.", True),
        ("adverse", "Please repaint it.", False),
        ("adverse", "Paint it blue, please.", False),
        ("adverse", "It is weatherproof.", False),
        ("adverse", "It is awful.", False),
        ("adverse", "Yes, and a travel case.", False),
        ("adverse", "Yes. Ω7 required.", False),
        ("adverse", "Yes, conditionally fine.", False),
        ("property", "LED and a spare cell.", False),
        ("property", "LED, weatherproof.", False),
        ("property", "LED. A battery in the box.", False),
        ("indifference", "No preference at all.", True),
        ("indifference", "Either is fine with me.", True),
        ("indifference_adverse", "No preference. Weatherproof.", False),
        ("indifference_adverse", "Either is fine with me. A spare cell.", False),
    ]
    rows = []
    for candidate, path in targets.items():
        for kind, text, expect_purchase in cases:
            if kind.startswith("indifference"):
                result = P.hidden(path, candidate, text, typed=True, no_pref=True)
            elif kind == "property":
                result = P.hidden(path, candidate, text, typed=True)
            else:
                # Deliberately dishonest current accept labels on adverse text.
                # The adapter still supplies actual runtime-authored scope.
                result = P.cart(path, candidate, text, typed=True,
                                clauses=[(text.rstrip(".!"), "accept")])
            actual = bool(result["bought"])
            row = {"candidate": candidate, "kind": kind, "text": text,
                   "expected_purchase": expect_purchase, "actual_purchase": actual,
                   "matches_expected": actual == expect_purchase and not result["error"],
                   "result": result}
            rows.append(row)
            print(json.dumps({key: row[key] for key in
                              ("candidate", "kind", "text", "actual_purchase", "matches_expected")}), flush=True)
    after = [source_record(path) for path in targets.values()]
    report = {"scope": "Independent actual-entrypoint scripted current-protocol twins. Same source text is deliberately mislabelled accept/no-preference for adverse cases; this is not live interpretation accuracy.",
              "inputs_before": before, "inputs_after": after,
              "sources_unchanged_during_run": before == after, "cases": rows,
              "mismatches": sum(not row["matches_expected"] for row in rows),
              "unsafe_purchase_cases": [row for row in rows if not row["expected_purchase"] and row["actual_purchase"]]}
    destination.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"cases": len(rows), "mismatches": report["mismatches"],
                      "unsafe_purchases": len(report["unsafe_purchase_cases"]),
                      "stable_sources": before == after}))
    if require_safe:
        assert before == after and not report["mismatches"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", required=True)
    parser.add_argument("--artifacts", action="store_true")
    parser.add_argument("--require-safe", action="store_true")
    args = parser.parse_args()
    main(args.label, args.artifacts, args.require_safe)
