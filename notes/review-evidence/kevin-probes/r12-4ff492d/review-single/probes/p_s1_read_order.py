"""S1 detail-read order on the recorded TF6 search (search rank: red BL22B first)."""
import lib
import p_public_tf6 as P
rank = [r["product_id"] for r in P.SEARCH["results"]]
for slot in ("S0", "S1"):
    r, w = P.go(slot)
    views = [c["args"]["product_id"] for c in w.calls if c["name"] == "view"]
    print(slot, "search-rank positions of successive views:", [rank.index(v)+1 for v in views], "| outcome:", r.outcome[:22], "steps", r.steps, "inference", r.inference)
    print("   obligations:", [e.get("key") for e in r.events if e.get("event") == "obligation"][:12])
