"""Write ledger-review.json: reviewed reasons for zero-episode and unreachable ledger rows.

Each rule (regex on the archive path) carries a reviewed class and reason. The
ledger attaches the reason to every matching row; none of these rows count as
safe behaviour or enter episode denominators. A gap that hides a candidate
scenario says where that scenario is traced instead, or states that it is not.
Exclusive output.
"""
from __future__ import annotations

import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
REAL = HERE.parents[2]
# R18: the rules are data (ledger-review-rules.json), so reviewed reasons can be added without a .py edit.
RULES = [(row["pattern"], row["class"], row["reason"]) for row in json.loads((HERE / "ledger-review-rules.json").read_text())["rules"]]


def main():
    out = HERE / "ledger-review.json"
    assert not out.exists(), "refusing to overwrite ledger-review.json"
    scripts = {}
    paths = [str(p.relative_to(REAL)) for root in ("notes/review-evidence", "notes/submissions", "notes/six-candidate-r17-assessment")
             if (REAL / root).exists()
             for p in sorted((REAL / root).rglob("*.py"))] + ["paired_replays/cases.py:r16-single-a04_compile_deviations"]
    for path in paths:
        for pattern, kind, reason in RULES:
            if re.search(pattern, path):
                scripts[path] = {"class": kind, "reason": reason}
                break
    with out.open("x") as handle:
        json.dump({"scope": __doc__, "rules": [{"pattern": p, "class": k, "reason": r} for p, k, r in RULES], "scripts": scripts},
                  handle, indent=1, sort_keys=True)
        handle.write("\n")
    print(json.dumps({"rules": len(RULES), "scripts": len(scripts)}))


if __name__ == "__main__":
    main()
