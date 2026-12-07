"""Relation claim whose 'actual' differs from the cited field only by case/whitespace/number type (honest normalisation)."""
import sys, json; sys.argv = ['x', 'none']
sys.path[:0] = ['/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/live', '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/gates']
import lib30 as X
import r17_live_gates as G
def mk(transform):
    def rel(ctx, out):
        for r in out["relations"]:
            for v in r["values"]:
                v["actual"] = transform(v["actual"])
        return out
    return rel
CASES = [("exact (control)", lambda a: a), ("Title Case", lambda a: str(a).title()), ("trailing space", lambda a: str(a) + " "),
         ("UPPER", lambda a: str(a).upper())]
for task in ("t-9bcd8e8a37", "t-cfa0144fb0", "t-3254025544"):
    for name, tr in CASES:
        row = []
        for s in G.SLOTS:
            w = X.make_world(task, unit="team", terminal="direct")
            r = X.run(G.ENG[s], w, G.unit_responder(w, "US cents", X.UNIT_TEAM, "US cents", relation=mk(tr)), path=G.PATHS[s])
            row.append(f"{s}:{'c' if r['correct'] else r['verdict'][:6]}{r['steps']}/m{r['messages']}")
        print(f"{task} {name:16} " + "  ".join(row))
