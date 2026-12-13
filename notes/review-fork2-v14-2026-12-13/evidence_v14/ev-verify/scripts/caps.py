"""Independent recount of cap refusals in the v14 smoke: estimate per paid_eval.py:125-129 (r18), cumulative spend
in log order (workers=1), per-run model of refused calls, and episode outcomes."""
import json, sys, collections
E = '/work/_tensor/oro/private/oro/forks/fork_2/eval/'
PRICE = {'haiku': (1.5e-6, 7.5e-6), 'luna': (2.0e-6, 1.2e-5), 'sonnet': (4.5e-6, 2.25e-5)}
def est(p):
    m = p.get('model', '')
    pi, po = next((v for k, v in PRICE.items() if k in m), PRICE['sonnet'])
    return len(json.dumps(p, ensure_ascii=False).encode()) / 3.0 * pi + int(p.get('max_tokens') or 4096) * po
for r in sys.argv[1:]:
    summ = json.load(open(E + r + '/summary.json'))
    cap = summ['limit_usd']
    spent = 0.0
    refused = collections.Counter(); maxest = collections.defaultdict(float)
    for l in open(E + r + '/calls.jsonl'):
        x = json.loads(l)
        e = est(x['request'])
        mod = x['model'].split('/')[-1]
        if x.get('capped'):
            refused[(x['episode'][:40], mod, x['request'].get('max_tokens'), round(e, 4), round(spent, 4), spent + e > cap)] += 1
        else:
            maxest[mod] = max(maxest[mod], e)
            spent += x.get('cost') or 0.0
    print('==', r, 'cap', cap, 'spent', round(spent, 6), 'summary spent', summ['spent_usd'], 'refused', sum(refused.values()), summ['refused_by_limit'])
    for k, v in refused.items():
        print('   refused x%d' % v, k)
    print('   max estimate of allowed calls by model', {k: round(v, 4) for k, v in maxest.items()})
    for l in open(E + r + '/episodes.jsonl'):
        x = json.loads(l)
        print('   EP', str(x.get('task') or x.get('episode') or x.get('id'))[:60], {k: x[k] for k in x if k in ('category', 'verdict', 'correct', 'parts', 'goals', 'part_verdicts', 'outcome')})
