"""Compile acceptance of honest encodings of real goals: money_unit spelling, budget scale, clause ledger present/absent."""
import sys, copy
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single")
import lib16, live16, goals16
from lib16 import A, MP
CASES = [("US cents", None), ("cents", None), ("USD", "dollars"), ("USD", None), ("", None), ("US cents", "noclauses")]
for gname in ("cola_single", "shirt_poly", "tv43", "mary_janes", "cola_halal_cheapest"):
    for unit, mod in CASES:
        row = []
        for slot in ("S0", "S1", "S0sub"):
            g = goals16.ALL[gname](unit=unit, clauses=(mod != "noclauses"))
            c = g["contract"]
            if mod == "dollars":
                c["rules"]["budget"] = c["rules"]["budget"] / 100
            w = live16.LiveWorld(g["query"], g["products"]); base = w.default_shopper
            w.shopper = lambda t, base=base: base(t) if base(t).startswith("Yes") else "No preference."
            m = live16.LiveModel(w, c, g["conditions"], g["kind"])
            with MP():
                r = live16.run(w, m, A[slot])
            compiled = any(e.get("event") == "compiled_request" for e in r.events)
            reasons = sorted({e.get("reason") for e in r.events if e.get("event") == "blocked"} | {str(x.get("reason") if isinstance(x, dict) else x)[:40] for x in m.compile_errors if x})
            row.append(f"{slot}:{'C' if compiled else 'X'}/{r.outcome[:10]}/st{r.steps}/inf{r.inference} {reasons if not compiled else ''}")
        print(f"{gname:20} len={len(g['query'])} unit={unit or 'EMPTY':9} {mod or '':10} " + " | ".join(row))
