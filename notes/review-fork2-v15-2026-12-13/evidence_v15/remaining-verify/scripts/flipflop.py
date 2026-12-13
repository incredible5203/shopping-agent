"""Swap-and-swap-back before the first end call: a cart state (set of ids) that recurs after a different non-empty
state, within cart writes before the first end call. Race 52 cache. Also by steps left at first end call."""
import sys, pickle, collections, json
sys.dont_write_bytecode = True
d = pickle.load(open(sys.argv[1], 'rb')); runs = d['runs']; TRAIN, SASU = sys.argv[2], sys.argv[3]
ENDS = {'order_end', 'TaskWrapUp', 'order_item', 'pass_request'}
lim = collections.defaultdict(int)
for r in runs: lim[r['task']] = max(lim[r['task']], r.get('bsteps') or 0)
def state(e):
    tool, args, obs = e[1], e[2] or {}, e[3]
    if tool == 'stash_to_basket':
        o = obs.get('observation', obs) if isinstance(obs, dict) else {}
        if isinstance(o, dict) and 'selection' not in o:
            o = next((v for v in o.values() if isinstance(v, dict) and 'selection' in v), o)
        sel = o.get('selection') if isinstance(o, dict) else None
        if sel is None: return None
        return frozenset(x.get('ref_ref') for x in sel if (x.get('item_pieces') or 0) > 0)
    if tool == 'HoldToBasket':
        return frozenset(x.get('ChosenListingId') for x in (args.get('FullPicks') or []) if (x.get('QtyWanted') or 0) > 0)
    if tool == 'hold_item':
        return frozenset(x.get('item_id') for x in (args.get('stuff') or []) if (x.get('units_total') or 0) > 0)
    return None
def who(a): return 'train' if a == TRAIN else 'sasu' if a == SASU else 'field'
cnt = collections.Counter(); late = collections.Counter(); n = collections.Counter(); tasks = collections.defaultdict(list)
for r in runs:
    a = who(r['aid']); n[a] += 1
    ev = r['ev']
    fe = next((e for e in ev if e[1] in ENDS), None)
    stop = fe[0] if fe else 10 ** 9
    seq = []
    for e in ev:
        if e[0] >= stop: break
        s = state(e)
        if s is None: continue
        if not seq or seq[-1] != s: seq.append(s)
    flip = any(seq[i] == seq[j] and seq[i] and any(seq[k] != seq[i] and seq[k] for k in range(i + 1, j)) for i in range(len(seq)) for j in range(i + 2, len(seq)))
    if flip:
        cnt[a] += 1
        if fe and lim[r['task']] - fe[0] <= 1: late[a] += 1
        if a in ('train', 'sasu'): tasks[a].append((r['task'], r['val'][:6], r['verdict'], r.get('fail'), fe[0] if fe else None, lim[r['task']]))
print('runs with swap-and-back before first end call:', {a: f'{cnt[a]}/{n[a]}' for a in n})
print('  of them with first end call at <=1 left:', dict(late))
for a in ('train', 'sasu'):
    print(a)
    for t in tasks[a]: print('   ', t)
