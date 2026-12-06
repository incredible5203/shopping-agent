"""Deterministic MULTI money gate over all 30 real goals (no model involved).
For each goal: honest budget {value, unit, quote=sentence containing the amount}, question_limit present/absent.
Calls the submitted bound_strictness/financial_unit_scope exactly as CandidateTable._validate_contract does."""
import json, re, sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/forensics/scripts")
import harness as h
path, tag = sys.argv[1], sys.argv[2]
m = h.load_agent(path, "multi_money_" + tag)
rows = []
summary = {}
for tid, q in sorted(h.GOALS.items()):
    amt = re.search(r"(\d+) US cents", q)
    sent = [s for s in re.split(r"(?<=[.!?])\s+", q) if amt.group(0) in s][0].rstrip(".")
    ql = re.search(r"Total of 3 messages from your side, no more", q)
    for unit in ["US cents", "cents", "USD", "¢"]:
        for with_ql in (True, False):
            ctx = {"items": [], "predicates": [], "question_limit": {"value": 3, "quote": ql.group(0)} if with_ql else None,
                   "objective": None, "duties": []}
            try:
                res = m.bound_strictness(q, int(amt.group(1)), unit, ctx)
                verdict = "upper_strict" if res is True else "upper_inclusive" if res is False else "unresolved(None)"
            except ValueError as e:
                verdict = "ValueError: " + str(e)
            key = f"unit={unit!r} question_limit={'yes' if with_ql else 'no'}"
            summary.setdefault(key, {}).setdefault(verdict, []).append(tid)
            rows.append({"task": tid, "unit": unit, "question_limit": with_ql, "budget_sentence": sent, "verdict": verdict})
out = {"summary": {k: {v: len(t) for v, t in d.items()} for k, d in summary.items()}, "detail": summary, "rows": rows}
open(f"/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/forensics/multi/money_gate_{tag}.json", "w").write(json.dumps(out, indent=1))
print(json.dumps(out["summary"], indent=1))
