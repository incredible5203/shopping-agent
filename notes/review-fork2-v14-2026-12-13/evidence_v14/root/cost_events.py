import json, glob, os, collections, sys
base = '/work/_tensor/oro/private/oro/forks/fork_2/eval/'
runs = sys.argv[1:]
for r in runs:
    d = base + r
    summ = json.load(open(d + '/summary.json'))
    slot = next(iter(summ['slots'].values()))
    eps = [json.loads(l) for l in open(d + '/episodes.jsonl')]
    costs = sorted(e.get('cost_usd') or 0 for e in eps)
    agg = collections.Counter(); per = []
    for f in sorted(glob.glob(d + '/events/*.json')):
        ev = json.load(open(f))
        k = collections.Counter(e.get('kind') for e in ev)
        skips = [e for e in ev if e.get('kind') == 'spend_skip']
        pl = [e for e in ev if e.get('kind') == 'plan_light']
        fails = [e for e in ev if e.get('kind') == 'llm_fail']
        items = next((e['items'] for e in ev if e.get('kind') == 'calls_scaled'), 1)
        agg['episodes'] += 1
        agg['plan_light'] += bool(pl)
        agg['spend_skip'] += bool(skips)
        agg['llm_fail'] += bool(fails)
        per.append((os.path.basename(f)[:40], items, len(skips), [round(s.get('cost', 0), 4) for s in skips[:2]], len(pl), [(x.get('status'), str(x.get('body'))[:50]) for x in fails[:1]]))
    print(f"== {r}: limit ${summ.get('limit_usd')} spent ${summ.get('spent_usd')} refused_by_limit {summ.get('refused_by_limit')} correct {slot.get('correct')}/{slot.get('episodes')} cats {slot.get('categories')}")
    print('   episode cost max', costs[-1] if costs else None, 'mean', round(sum(costs) / max(1, len(costs)), 4))
    print('   episodes with plan_light', agg['plan_light'], 'with spend_skip', agg['spend_skip'], 'with llm_fail', agg['llm_fail'], 'of', agg['episodes'])
    for p in per:
        if p[2] or p[4] or p[5]:
            print('     ', p)
