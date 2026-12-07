import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2")
import adjudicate_hist_single as H
for idx in (56, 37, 535, 615, 617):
    deltas = collections.Counter()
    for ce in H.required(idx):
        a, b, ka, kb = H.ep_pair(idx, ce["index"])
        if not H.has_order(a) and not H.has_order(b) and H.steps(b) > H.steps(a):
            deltas[(H.short_ident(b).split(".")[0], H.steps(b) - H.steps(a), H.infs(b) - H.infs(a))] += 1
    print(idx, sorted(deltas.items(), key=lambda x: -x[0][1])[:12])
