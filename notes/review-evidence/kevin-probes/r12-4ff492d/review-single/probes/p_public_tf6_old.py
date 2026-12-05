"""Same recorded-shape TF6 world; old (7a65782) vs new step sweeps, and S1 trace at limit 13."""
import lib
import p_public_tf6 as P
OLD = lib.agents(old=True)
P.A.update(OLD)
for slot in ("S0old", "S0", "S1old", "S1"):
    r, w = P.go(slot)
    print(f"{slot:6} (a) limit30: {r.outcome[:40]} steps={r.steps} infer={r.inference}")
    print(f"{slot:6} (a) sweep:", " ".join(f"{n}:{'B' if P.go(slot, limit=n)[1].orders else '-'}" for n in range(5, 16)))
    r, w = P.go(slot, stockout=True)
    print(f"{slot:6} (b) stockout real shape: {r.outcome[:60]} steps={r.steps} infer={r.inference}")
for n in (9, 13):
    r, w = P.go("S1", limit=n)
    print(f"S1 limit {n}: {r.outcome[:30]} calls={r.calls} last_events={[ (e.get('event'), e.get('key') or e.get('reason') or e.get('outcome')) for e in r.events if e.get('event') in ('obligation','blocked','episode')][-5:]}")
