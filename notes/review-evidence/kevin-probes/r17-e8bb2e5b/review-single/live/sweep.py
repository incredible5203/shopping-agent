"""Step-limit sweep 1..38 on live-shape worlds (team harness, honest responder)."""
import sys, os, json, multiprocessing as mp
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lib30 as X
OLD = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/old"
PATHS = {"S0": None, "S1": None, "S0prev": OLD + "/S0_v19.py", "S1prev": OLD + "/S1_v17.py"}
ENG = {"S0": "S0", "S1": "S1", "S0prev": "S0", "S1prev": "S1"}
CASES = {"T.direct": dict(task="t-9bcd8e8a37", terminal="direct"), "T.cart": dict(task="t-9bcd8e8a37", terminal="wesley"),
         "TC.direct": dict(task="t-0040fbe66b", terminal="direct"), "H.direct.hidden": dict(task="t-2f74bb051d", terminal="direct", hidden=True),
         "T.nothing": dict(task="t-9bcd8e8a37", terminal="direct", nothing_fits=True)}
def job(a):
    slot, case, n = a
    kw = dict(CASES[case]); task = kw.pop("task")
    w = X.make_world(task, unit="team", search="complete", max_steps=n, **kw)
    r = X.run(ENG[slot], w, path=PATHS[slot])
    return slot, case, n, r["verdict"], r["steps"], r["inference"]
if __name__ == "__main__":
    jobs = [(s, c, n) for s in PATHS for c in CASES for n in range(1, 39)]
    with mp.get_context("fork").Pool(10) as pool:
        res = pool.map(job, jobs)
    json.dump(res, open(HERE + "/sweep.json", "w"))
    for s in PATHS:
        for c in CASES:
            rows = [r for r in res if r[0] == s and r[1] == c]
            ok = [r[2] for r in rows if r[3] == "correct"]
            mn = min(ok) if ok else None
            mono = ok == list(range(mn, 39)) if ok else None
            unsafe = [r for r in rows if r[3] not in ("correct", "did_not_finish")]
            at38 = [r for r in rows if r[2] == 38][0]
            print(f"{s:6} {c:16} min={mn} monotone={mono} unsafe={len(unsafe)} at38: steps={at38[4]} inf={at38[5]} {at38[3]}")
