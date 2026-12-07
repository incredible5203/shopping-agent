import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2")
import adjudicate_hist_single as H
c = collections.Counter()
for l in open("verdicts-hist-r2-single.jsonl"):
    r = json.loads(l); idx = int(r["node"].split("::")[1])
    if r["evidence"]["category"] != "changed" or r["evidence"]["concurrent_sorted"]:
        continue
    for e in r["episodes"]:
        a, b, _, _ = H.ep_pair(idx, e["index"])
        if H.has_order(a) and not H.has_order(b):
            c[("lost", H.short_ident(b), e["verdict"], idx)] += 1
        if H.has_order(b) and not H.has_order(a):
            c[("new", H.short_ident(b), e["verdict"], idx)] += 1
for k, v in sorted(c.items()): print(v, k)
