import sys, json, collections, traceback
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2")
import adjudicate_hist_single as H
for idx in (37, 56, 57, 535, 616, 615, 617):
    try:
        if idx in (615, 617):
            per, job_v, jobs = H.adj_live_gates(idx)
            print(idx, "jobs", collections.Counter(v[0] for v in job_v.values()))
        else:
            per = H.HANDLER[idx](idx)
        print(idx, collections.Counter(p["verdict"] for p in per))
        for p in per:
            if p["verdict"] in H.BLOCKING:
                print("    ", p["index"], p["verdict"], p["reason"][:400])
    except Exception as e:
        print(idx, "FAILED"); traceback.print_exc()
