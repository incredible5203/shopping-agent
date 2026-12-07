import json, sys, collections, statistics
rows = [json.loads(l) for l in open(sys.argv[1] if len(sys.argv) > 1 else "grid30.jsonl")]
COST = 0.014
by = collections.defaultdict(list)
for r in rows: by[(r["regime"], r["slot"])].append(r)
regs = list(dict.fromkeys(r["regime"] for r in rows))
print(f"{'regime':34} {'slot':6} n  comp corr unsafe/wrong  stops(by stage)                         steps(mean/max) inf(mean/max) $/ep(mean) msgs  cheap_corr/9")
for rg in regs:
    for slot in ("S0prev", "S0", "S1prev", "S1"):
        R = by.get((rg, slot), [])
        if not R: continue
        comp = sum(r.get("compiled", False) for r in R)
        corr = sum(r.get("correct", False) for r in R)
        wrong = [r for r in R if r.get("verdict") not in ("correct", "did_not_finish")]
        stops = collections.Counter((r.get("stage") or r.get("reason") or "?") for r in R if r.get("verdict") == "did_not_finish")
        st = [r["steps"] for r in R]; inf = [r["inference"] for r in R]
        ch = sum(r.get("correct", False) for r in R if r.get("cheapest"))
        nch = sum(1 for r in R if r.get("cheapest"))
        print(f"{rg:34} {slot:6} {len(R):2} {comp:4} {corr:4} {len(wrong):3} {str(dict(stops)):50} {statistics.mean(st):5.1f}/{max(st):2} {statistics.mean(inf):5.1f}/{max(inf):2} {COST*statistics.mean(inf):6.3f} {statistics.mean(r['messages'] for r in R):4.1f} {ch}/{nch}")
        for r in wrong:
            print("      WRONG", r["task"], r["verdict"], r.get("details"))
