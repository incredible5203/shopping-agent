import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2")
import adjudicate_hist_single as H
for idx in (615, 617):
    per, job_v, jobs = H.adj_live_gates(idx)
    c = collections.Counter((v[0], v[1].split(" [")[0][:120], jobs[k][0], jobs[k][2]) for k, v in job_v.items())
    print("=====", idx)
    for k, v in sorted(c.items(), key=lambda x: (x[0][2], x[0][3])): print("  ", v, k)
    if idx == 615: print(job_v[0])
