"""Among (task) where a run's first end call was refused: steps left at that refused first end call, by agent group; plus
Fisher test of no_final_order rate train vs field. Usage: refusal_tasks52.py CACHE TRAIN SASU"""
import sys, pickle, collections, math
sys.dont_write_bytecode = True
d = pickle.load(open(sys.argv[1], 'rb')); runs = d['runs']; TRAIN, SASU = sys.argv[2], sys.argv[3]
ENDS = {'order_end', 'TaskWrapUp', 'order_item', 'pass_request', 'finalize_order', 'refuse', 'finalizeOrder', 'abstainOrder', 'finalizeNow', 'orderStandDown', 'buyItem', 'passOrder', 'buy', 'refuseNow', 'OrderItem', 'RefuseNow'}
def refused(o):
    if not isinstance(o, dict): return False
    for src in (o, o.get('observation') if isinstance(o.get('observation'), dict) else {}):
        for k, v in src.items():
            if isinstance(v, list) and v and all(isinstance(x, str) for x in v): return True
    return False
lim = collections.defaultdict(int)
for r in runs: lim[r['task']] = max(lim[r['task']], r.get('bsteps') or 0)
def who(a): return 'train' if a == TRAIN else 'sasu' if a == SASU else 'field'
left_ref = collections.defaultdict(collections.Counter)
after = collections.defaultdict(list)
for r in runs:
    ends = [e for e in r.get('ev', []) if e[1] in ENDS]
    if not ends or not refused(ends[0][3]): continue
    left = lim[r['task']] - ends[0][0]
    a = who(r['aid'])
    left_ref[a][str(left) if left <= 4 else '5+'] += 1
for a in ('train', 'sasu', 'field'):
    tot = sum(left_ref[a].values())
    print(a, 'refused first end calls', tot, 'left dist', dict(sorted(left_ref[a].items())), 'share left<=1: %.3f' % ((left_ref[a]['0'] + left_ref[a]['1']) / tot if tot else 0))
def fisher(a, b, c, d_):
    # one-sided P(X>=a) hypergeometric, a=train hits, b=train non, c=other hits, d=other non
    n1 = a + b; n2 = c + d_; k = a + c; N = n1 + n2
    def C(n, r): return math.comb(n, r)
    p = sum(C(n1, x) * C(n2, k - x) for x in range(a, min(n1, k) + 1)) / C(N, k)
    return p
nfo = collections.Counter(); n = collections.Counter()
for r in runs:
    a = who(r['aid']); n[a] += 1
    if r.get('term') == 'no_final_order': nfo[a] += 1
t, f = nfo['train'], nfo['field'] + nfo['sasu']
print('no_final_order train %d/%d vs others %d/%d, one-sided Fisher p=%.2g' % (t, n['train'], f, n['field'] + n['sasu'], fisher(t, n['train'] - t, f, n['field'] + n['sasu'] - f)))
