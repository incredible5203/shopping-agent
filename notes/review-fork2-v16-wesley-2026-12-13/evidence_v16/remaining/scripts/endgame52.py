"""Race endgame measures from my cache. Usage: endgame52.py CACHE.pkl TRAIN_AID SASU_AID"""
import sys, pickle, collections, json, math
sys.dont_write_bytecode = True
d = pickle.load(open(sys.argv[1], 'rb')); runs = d['runs']
TRAIN, SASU = sys.argv[2], sys.argv[3]
ENDS = {'order_end', 'TaskWrapUp', 'order_item', 'pass_request', 'finalize_order', 'refuse', 'finalizeOrder', 'abstainOrder', 'finalizeNow', 'orderStandDown', 'buyItem', 'passOrder', 'buy', 'refuseNow', 'OrderItem', 'RefuseNow'}
def refused(o):
    if not isinstance(o, dict): return False
    for src in (o, o.get('observation') if isinstance(o.get('observation'), dict) else {}):
        for k, v in src.items():
            if isinstance(v, list) and v and all(isinstance(x, str) for x in v):
                return True
    return False
lim = collections.defaultdict(int)
for r in runs:
    lim[r['task']] = max(lim[r['task']], r.get('bsteps') or r.get('steps') or 0)
def who(a): return 'train' if a == TRAIN else 'sasu' if a == SASU else 'field'
nfo = collections.Counter(); n = collections.Counter()
dist = collections.defaultdict(collections.Counter); refd = collections.defaultdict(collections.Counter)
first_exec0 = collections.Counter()
per_agent0 = collections.Counter(); per_agent_n = collections.Counter(); per_agent_nfo = collections.Counter()
rows = []
for r in runs:
    a = who(r['aid']); n[a] += 1; per_agent_n[r['aid']] += 1
    if r.get('term') == 'no_final_order':
        nfo[a] += 1; per_agent_nfo[r['aid']] += 1
    ends = [e for e in r.get('ev', []) if e[1] in ENDS]
    if not ends: continue
    e0 = ends[0]
    left = lim[r['task']] - (e0[0] or 0)
    b = str(left) if left <= 4 else '5+'
    dist[a][b] += 1
    if refused(e0[3]): refd[a][b] += 1
    if left == 0: per_agent0[r['aid']] += 1
    if a in ('train', 'sasu') and r.get('term') == 'no_final_order':
        rows.append((a, r['task'], r['fam'], r['val'][:6], r['verdict'], r.get('fail'), 'first_end_step', e0[0], 'lim', lim[r['task']], 'refused', refused(e0[3]), 'nends', len(ends)))
print('runs', dict(n))
print('no_final_order', dict(nfo))
for a in ('train', 'sasu', 'field'):
    print(a, 'first end call: steps left dist', dict(sorted(dist[a].items())), '| refused at it', dict(sorted(refd[a].items())))
print('no_final_order rows (train/sasu):')
for x in rows: print('  ', x)
print('per agent: runs, first end with 0 left, no_final_order')
for aid in sorted(per_agent_n, key=lambda x: -per_agent0[x]):
    print('  ', aid[:8], who(aid), per_agent_n[aid], per_agent0[aid], per_agent_nfo[aid])
