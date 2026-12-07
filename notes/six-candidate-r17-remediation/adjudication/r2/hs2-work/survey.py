import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2")
import adjudicate_hist_single as H
t = json.load(open("/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2/todo-hist-single.json"))
KEY = {r["key"]: r for r in H.C["records"]}
skip = set(int(x) for x in sys.argv[1:])
for k in t:
    r = KEY[k]; idx = r["index"]
    if r["category"] != "changed" or idx in skip: continue
    req = H.required(idx)
    c = collections.Counter()
    for ce in req:
        a, b, ka, kb = H.ep_pair(idx, ce["index"])
        c[(ce["category"], H.short_ident(a), H.short_ident(b), H.outcome(a)[:30], H.outcome(b)[:30])] += 1
    print(idx, r["script"].split("/")[-1], len(req))
    for kk, v in c.most_common(12):
        print("    ", v, kk)
