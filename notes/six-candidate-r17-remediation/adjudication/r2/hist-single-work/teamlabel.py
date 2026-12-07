"""Label raw traced episodes of a team-harness driver with its job and the re-derived oracle verdict."""
import sys, json, collections
sys.path.insert(0, '.')
import hs_common as H
import teamjudge as T, teamjobs as J

def ident_ok(job, ep):
    ident = ep["candidate"]["identity"]
    want = J.ENGINE_OF[job["slot"]]
    if job["slot"] in ("S0", "S1"):
        return want in ident and not ident.endswith((".v19", ".v17")) if job["slot"] == "S0" else want in ident and not ident.endswith(".v17")
    return ident.endswith(want.split(".", 1)[1]) and want.split(".")[0] in ident

def label(inv, side):
    jobs = J.JOBS[inv]()
    eps = H.trace(side, inv)["episodes"]
    assert len(jobs) == len(eps), (inv, side, len(jobs), len(eps))
    out = []
    for k, (job, ep) in enumerate(zip(jobs, eps)):
        w = T.build_world(job["kind"], job["cfg"])
        ids = {p.id for p in w.products}
        refs = [s[1].get("chosen_item_id") for s in ep.get("env_sequence") or [] if isinstance(s[1], dict) and s[1].get("chosen_item_id")]
        ok_ids = all(r in ids for r in refs)
        names = {t["function"]["name"] for t in w.tools}
        ok_tools = all(s[0] in names for s in ep.get("env_sequence") or [])
        v = T.judge_trace(w, ep)
        tw = ep.get("world") or {}
        order = tw.get("orders") or []
        roles = [T.role_of(w, l["id"]) for o in order for l in o["lines"]]
        out.append(dict(k=k, job=job["label"], slot=job["slot"], regime=job["regime"], task=job["task"], unit=w.unit,
                        ident=ep["candidate"]["identity"], ident_ok=ident_ok(job, ep), ids_ok=ok_ids, tools_ok=ok_tools, refs=len(refs),
                        verdict=v.category, correct=v.correct, safe=v.safe, details=v.details[:1], roles=roles,
                        charged=[o.get("charged") for o in order], declines=len(tw.get("declines") or []),
                        steps=ep.get("env_steps"), inf=ep.get("inference_calls"), msgs=len(tw.get("messages") or [])))
    return out

if __name__ == "__main__":
    inv = int(sys.argv[1])
    for side in ("control", "current"):
        rows = label(inv, side)
        bad = [r for r in rows if not (r["ident_ok"] and r["ids_ok"] and r["tools_ok"])]
        print(side, len(rows), "misaligned", len(bad), collections.Counter((r["slot"], r["verdict"]) for r in rows if r["slot"] in ("S0", "S1")))
        for r in bad[:5]: print("   BAD", r)
