import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2")
import adjudicate_hist_single as H
R1 = "/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/release-historical"
import gzip
for idx in (615, 617):
    jobs = H.lg_jobs(idx)
    A, B = H.raw_eps("control", idx), H.raw_eps("current", idx)
    V22 = json.load(gzip.open(f"{R1}/current/{idx:04d}.trace.json.gz"))["episodes"]
    for k, (sec, r, s) in enumerate(jobs):
        if sec == "G" and s in ("S0", "S1"):
            print(idx, k, sec, r + 1, s, H.lg_rule(sec, r)[1][:40], "| v21:", H.outcome(A[k]), H.steps(A[k]), "| r1:", H.short_ident(V22[k]), H.outcome(V22[k]), H.steps(V22[k]), "| r2:", H.short_ident(B[k]), H.outcome(B[k]), H.steps(B[k]))
