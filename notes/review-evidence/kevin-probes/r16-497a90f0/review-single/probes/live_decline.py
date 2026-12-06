"""Nothing fits (every polyester shirt over budget / out of stock). Every real goal says 'Nothing found? Just say so'.
Variants: money unit literal/empty; search result complete page (count_count == rows, further None)."""
import sys, copy
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single")
import lib16, live16, goals16
from lib16 import A, MP
for unit in ("US cents", ""):
    for slot in ("S0", "S1", "S0sub"):
        g = goals16.ALL["shirt_poly"](unit=unit)
        prods = copy.deepcopy(g["products"]); prods[1]["price"] = 520   # p-s2 now over 405
        w = live16.LiveWorld(g["query"], prods); base = w.default_shopper
        w.shopper = lambda t, base=base: base(t) if base(t).startswith("Yes") else "No preference."
        m = live16.LiveModel(w, g["contract"], g["conditions"], g["kind"])
        with MP():
            r = live16.run(w, m, A[slot])
        ep = [e.get("outcome") for e in r.events if e.get("event") == "episode"]
        print(f"unit={unit or 'EMPTY':8} {slot:6} {r.outcome:12} steps={r.steps} msgs={len(r.messages)} ep={ep[-1] if ep else None} blocked={sorted(set(r.blocked))} calls={r.calls}")
