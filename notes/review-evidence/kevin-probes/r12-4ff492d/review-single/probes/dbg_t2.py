import lib, json
import p_txn as T
for slot in ("S0", "S1"):
    r, w = T.go(slot, T.PriceRise, declared_complete=True, event=False)
    ev = [e for e in r.events if e.get("event") not in ("inference",)]
    print(slot, r.outcome)
    for e in ev[-12:]:
        print("   ", json.dumps({k: v for k, v in e.items() if k not in ("family", "implementation")})[:300])
    print("   cart at end:", w.cart)
