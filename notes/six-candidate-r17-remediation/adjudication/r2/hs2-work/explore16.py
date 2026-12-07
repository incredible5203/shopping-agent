import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2")
import adjudicate_hist_single as H
V = {int(json.loads(l)["node"].split("::")[1]): json.loads(l) for l in open("verdicts-hist-r2-single.jsonl")}
for idx in (618, 615, 617):
    c = collections.Counter()
    for e in V[idx]["episodes"]:
        a, b, _, _ = H.ep_pair(idx, e["index"])
        if H.outcome(a) == H.outcome(b) and H.steps(b) > H.steps(a):
            c[(e["verdict"], H.outcome(a)[:20], H.steps(b) - H.steps(a), e["reason"][:200])] += 1
    for k, v in c.most_common(): print(idx, v, k)
