import sys, json, collections, gzip
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2")
import adjudicate_hist_single as H
R1 = "/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/release-historical"
jobs618 = H.team_jobs(618)
for idx in (56, 57, 618):
    v22 = json.load(gzip.open(f"{R1}/current/{idx:04d}.trace.json.gz"))["episodes"]
    v23 = H.raw_eps("current", idx)
    for name, E in (("v22", v22), ("v23", v23)):
        s0 = [(k, e) for k, e in enumerate(E) if "verification_fsm" in H.ident(e) and H.ident(e).endswith(("v22", "v23"))]
        loops = [k for k, e in s0 if H.readds(e) >= 3]
        at38 = [k for k, e in s0 if H.steps(e) >= 38]
        extra = ""
        if idx == 618:
            extra = collections.Counter(jobs618[k]["regime"] for k in loops), collections.Counter(jobs618[k]["regime"] for k in at38)
        print(idx, name, len(E), "S0eps", len(s0), "loops", len(loops), "at38", len(at38), "maxsteps", max(H.steps(e) for _, e in s0), "maxinf", max(H.infs(e) for _, e in s0), extra)
