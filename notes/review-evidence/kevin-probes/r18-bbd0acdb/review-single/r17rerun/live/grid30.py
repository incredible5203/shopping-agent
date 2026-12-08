"""Full 30-goal live-shape grid: slots x regimes x goals. Writes JSONL to scratch."""
import sys, os, json, multiprocessing as mp, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
OLD = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/old"
PATHS = {"S0": None, "S1": None, "S0prev": OLD + "/S0_v19.py", "S1prev": OLD + "/S1_v17.py"}
ENG = {"S0": "S0", "S1": "S1", "S0prev": "S0", "S1prev": "S1"}
REGIMES = {
  # name: (harness, kwargs)
  "TH.team.direct.complete": ("TH", dict(unit="team", terminal="direct", search="complete")),
  "TH.team.direct.plain":    ("TH", dict(unit="team", terminal="direct", search="plain")),
  "TH.team.direct.live16":   ("TH", dict(unit="team", terminal="direct", search="live16")),
  "TH.team.cart.complete":   ("TH", dict(unit="team", terminal="wesley", wording="cart", search="complete")),
  "TH.team.trolley.complete":("TH", dict(unit="team", terminal="wesley", wording="trolley", search="complete")),
  "TH.team.trolley1.complete":("TH", dict(unit="team", terminal="kevin", wording="trolley", search="complete")),
  "TH.team.trolley.plain":   ("TH", dict(unit="team", terminal="wesley", wording="trolley", search="plain")),
  "TH.prices.direct.complete":("TH", dict(unit="prices", terminal="direct", search="complete")),
  "TH.prices.cart.complete": ("TH", dict(unit="prices", terminal="wesley", wording="cart", search="complete")),
  "TH.prices.trolley.complete":("TH", dict(unit="prices", terminal="wesley", wording="trolley", search="complete")),
  "TH.none.direct.complete": ("TH", dict(unit="none", terminal="direct", search="complete")),
  "TH.none.trolley.complete":("TH", dict(unit="none", terminal="wesley", wording="trolley", search="complete")),
  "TH.team.direct.complete.hidden": ("TH", dict(unit="team", terminal="direct", search="complete", hidden=True)),
  "K16.team.trolley":  ("K16", dict(unit="team", cart_word="trolley")),
  "K16.team.cart":     ("K16", dict(unit="team", cart_word="cart")),
  "K16.prices.trolley":("K16", dict(unit="prices", cart_word="trolley")),
  "K16.none.trolley":  ("K16", dict(unit="none", cart_word="trolley")),
  "K16.team.trolley.completesearch": ("K16", dict(unit="team", cart_word="trolley", complete=True)),
}
def job(args):
    slot, regime, task = args
    import lib30 as X
    harness, kw = REGIMES[regime]
    kw = dict(kw)
    try:
        if harness == "TH":
            w = X.make_world(task, **kw); resp = X.responder_for(w)
        else:
            complete = kw.pop("complete", False)
            w = X.K16World(task, **kw)
            if complete:
                for t in w.tools:
                    if t["function"]["name"] == "find_goods":
                        t["function"]["description"] = X.L.SEARCH_DESCRIPTIONS["complete"] + (" " + w._unit_sentence if w._unit_sentence else "")
            resp = X.k16_responder(w)
        r = X.run(ENG[slot], w, resp, path=PATHS[slot])
        r.update(slot=slot, regime=regime, task=task, cheapest=w.spec.cheapest, hint=w.spec.hint)
        return r
    except Exception:
        return dict(slot=slot, regime=regime, task=task, crash=traceback.format_exc()[-600:])
if __name__ == "__main__":

    sys.path.insert(0, "/work/_tensor/oro/private/oro/tests")
    import r16_live_worlds as L
    regimes = sys.argv[1].split(",") if len(sys.argv) > 1 and sys.argv[1] != "all" else list(REGIMES)
    slots = sys.argv[2].split(",") if len(sys.argv) > 2 else list(PATHS)
    out = sys.argv[3] if len(sys.argv) > 3 else HERE + "/grid30.jsonl"
    tasks = sorted(L.GOAL_SPECS)
    jobs = [(s, rg, t) for rg in regimes for s in slots for t in tasks
            if not (REGIMES[rg][1].get("hidden") and not L.GOAL_SPECS[t].get("hint"))]
    with mp.get_context("fork").Pool(10) as pool, open(out, "w") as fh:
        for r in pool.imap_unordered(job, jobs, chunksize=2):
            fh.write(json.dumps(r, default=str) + "\n"); fh.flush()
    print("done", len(jobs))
