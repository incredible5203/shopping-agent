"""A01: honest compile contract for all 30 live goals, fed straight to each engine's own compile gate.

No inference: the contract is supplied as the compile candidate (S0: VerificationFSM.compile(candidate=...);
S1: PrecisionProofs.configure(raw)). Then a matched control that changes ONLY the budget sentence.
"""
import sys, re, copy, collections
sys.path.insert(0, __import__("os").path.dirname(__file__))
from llib import *

surface = Surface("A")
print("A01 compile sweep: honest contract (money_unit='US cents', budget=<literal>, budget_strict=false, questions_limit=3)")
tally = collections.Counter()
rows = {}
for tid, goal in GOALS.items():
    kind, quote = SWEEP[tid]
    spec = SPECS.get(tid, {})
    conds = spec.get("conds", [])
    c = honest_contract(goal, kind, quote, conds, search=spec.get("search"), surface=surface)
    res = []
    for e in ENGINES:
        r = compile_only(e, goal, c, surface)
        why = "ok" if r.ok else (r.error or {}).get("reason") if r.error else (r.exc or ",".join(r.blocked) or "False(no reason)")
        if not r.ok and r.exc and r.error:
            why = f"{r.exc} / {(r.error or {}).get('reason')}"
        res.append(f"{e}:{why}")
        tally[(e, why)] += 1
    rows[tid] = res
    print(tid, " | ".join(res))
print("\nTALLY")
for (e, why), n in sorted(tally.items()):
    print(f"  {e:6s} {n:2d} x {why}")
