import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2")
import adjudicate_hist_single as H
per, job_v, jobs, J, summary = H.adj_team(618)
print(collections.Counter(p["verdict"] for p in per))
print(collections.Counter(v[0] for v in job_v.values()))
for k, v in sorted(summary.items()): print("  ", k, v)
for k, v in job_v.items():
    if v[0] in H.BLOCKING or v[0] == "accepted_documented_tradeoff":
        print(k, v[0], v[1][:300])
A, B = H.raw_eps("control", 618), H.raw_eps("current", 618)
c = collections.Counter()
for k, job in enumerate(jobs):
    for side, E in (("control", A), ("current", B)):
        e = E[k]
        c[(side, job["slot"], job["regime"], "loop" if H.readds(e) >= 3 else "-", "38" if H.steps(e) >= 38 else "-", J[(side, k)]["verdict"])] += 1
for k, v in sorted(c.items()): print("  ", k, v)
