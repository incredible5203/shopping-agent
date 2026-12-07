import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2")
import adjudicate_hist_single as H
for idx in (56, 57):
    R = {s: H.hrows(s, idx) for s in ("control", "current")}
    E = {s: H.raw_eps(s, idx) for s in ("control", "current")}
    print(idx, "rows", len(R["control"]), len(R["current"]))
    print("  transitions", collections.Counter(f"{a[1]}:{a[3]}->{b[3]}" for a, b in zip(R["control"], R["current"])))
    for s in E:
        loops = [(k, H.short_ident(e), H.readds(e), H.steps(e), H.outcome(e)) for k, e in enumerate(E[s]) if H.readds(e) >= 3]
        mx = max(H.steps(e) for e in E[s])
        n38 = sum(1 for e in E[s] if H.steps(e) >= 38)
        print("  ", s, "readd>=3:", len(loops), collections.Counter((l[1], l[4][:12]) for l in loops), "max steps", mx, "eps>=38", n38,
              "readloop>=3", sum(1 for e in E[s] if H.read_loop(e) >= 3))
    # per engine steps
    for s in E:
        c = collections.Counter(H.short_ident(e) for e in E[s])
        print("  ", s, c)
