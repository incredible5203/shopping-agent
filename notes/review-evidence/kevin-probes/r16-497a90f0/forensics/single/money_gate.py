"""Deterministic SINGLE money gates (compile_checked lines 686-781) on all 30 real goals.

For each plausible honest money_unit a model could return, evaluate exactly the
regex gates the submitted compile_checked runs on the raw query, independent of
any other model output: money_operators -> known bounds, uncovered_financial_unit
(-> hard compile reject 'unowned_financial_unit'), unresolved_money_comparison
(-> 'monetary_relation_verification' reject unless a matching partial money ledger).
"""
import json, sys, re
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/forensics/scripts")
import harness as h

path = sys.argv[1] if len(sys.argv) > 1 else str(h.ROOT / "submitted/single_precision.py")
out = sys.argv[2] if len(sys.argv) > 2 else str(h.ROOT / "single/money_gate_submitted.json")
mod = h.load_agent(path, "single_gate")

UNITS = ["US cents", "cents", "USD", "¢", ""]
rows, summary = [], {}
for tid, goal in h.GOALS.items():
    data = h.problem(tid)
    for unit in UNITS:
        for qlimit in (3, None):
            m = mod.VerificationFSM(data, mod.InferenceModelPolicy(), [])
            m.rules = {"money_unit": unit, "budget": None, "questions_limit": qlimit}
            amount = re.search(r"(\d+) US cents", goal).group(1)
            m.rules["budget"] = int(amount)
            ops = m.money_operators(m.query)
            uncovered = m.uncovered_financial_unit(m.query)
            unresolved = (not m.initial_money_debts()) and m.unresolved_money_comparison(m.query)
            debts = m.initial_money_debts()
            verdict = "reject:unowned_financial_unit" if uncovered else ("reject:monetary_relation_verification" if unresolved else "pass")
            rows.append({"task": tid, "unit": unit, "questions_limit": qlimit, "bounds": [(str(a), s) for a, s, _ in ops], "debts": len(debts), "verdict": verdict})
            k = f"unit={unit!r} qlimit={qlimit}"
            summary.setdefault(k, {}).setdefault(verdict, 0)
            summary[k][verdict] += 1
fails = {}
for r in rows:
    if r["unit"] == "US cents" and r["questions_limit"] == 3 and r["verdict"] != "pass":
        fails[r["task"]] = (r["verdict"], h.GOALS[r["task"]])
json.dump({"artifact": path, "summary": summary, "us_cents_q3_failures": fails, "rows": rows}, open(out, "w"), indent=1)
print(json.dumps(summary, indent=1))
for t, (v, g) in fails.items():
    print(t, v, [s for s in re.split(r"(?<=[.!?])\s+", g) if "cent" in s])
