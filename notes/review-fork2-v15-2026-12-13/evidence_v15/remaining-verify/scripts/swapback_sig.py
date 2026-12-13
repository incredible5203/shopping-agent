"""Exact signature of an executed swap reverted by the next cart writes: cart state A (non-empty) -> A+{x} -> {x}+A-{y}
... -> back to A, all before the first end call, with the swap state reverted to A within 6 steps. Per agent group.
Usage: swapback_sig.py CACHE TRAIN SASU"""
import sys, pickle, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v15wf/remaining-verify/scripts')
d = pickle.load(open(sys.argv[1], 'rb')); runs = d['runs']; TRAIN, SASU = sys.argv[2], sys.argv[3]
ENDS = {'order_end', 'TaskWrapUp', 'order_item', 'pass_request', 'finalize_order', 'refuse', 'finalizeOrder', 'abstainOrder', 'finalizeNow', 'orderStandDown', 'buyItem', 'passOrder', 'buy', 'refuseNow', 'OrderItem', 'RefuseNow'}
lim = collections.defaultdict(int)
for r in runs: lim[r['task']] = max(lim[r['task']], r.get('bsteps') or 0)
def ids_in(x, keys=('ref_ref', 'item_product_id', 'ChosenListingId', 'item_id', 'id')):
    out = set()
    if isinstance(x, dict):
        for k, v in x.items():
            if k in keys and isinstance(v, str) and v.startswith('p-'): out.add(v)
            else: out |= ids_in(v, keys)
    elif isinstance(x, list):
        for v in x: out |= ids_in(v, keys)
    return out
CARTS = {'stash_to_basket': 'obs', 'HoldToBasket': 'args', 'hold_item': 'args'}
def state(e):
    t = e[1]
    if t == 'stash_to_basket':
        o = e[3]
        sel = None
        def find(o):
            if isinstance(o, dict):
                if 'selection' in o: return o['selection']
                for v in o.values():
                    s = find(v)
                    if s is not None: return s
            return None
        sel = find(o)
        if sel is None: return None
        return frozenset(x.get('ref_ref') for x in sel if (x.get('item_pieces') or 0) > 0)
    if t == 'HoldToBasket':
        return frozenset(x.get('ChosenListingId') for x in ((e[2] or {}).get('FullPicks') or []) if (x.get('QtyWanted') or 0) > 0)
    if t == 'hold_item':
        return frozenset(x.get('item_id') for x in ((e[2] or {}).get('stuff') or []) if (x.get('units_total') or 0) > 0)
    return None
def who(a): return 'train' if a == TRAIN else 'sasu' if a == SASU else 'field'
n = collections.Counter(); hit = collections.Counter(); hits = collections.defaultdict(list)
for r in runs:
    a = who(r['aid']); n[a] += 1
    ev = r['ev']; fe = next((e for e in ev if e[1] in ENDS), None); stop = fe[0] if fe else 10 ** 9
    seq = []
    for e in ev:
        if e[0] >= stop: break
        s = state(e)
        if s is None: continue
        if not seq or seq[-1][1] != s: seq.append((e[0], s))
    found = None
    for i in range(len(seq)):
        A = seq[i][1]
        if not A: continue
        for j in range(i + 1, len(seq)):
            B = seq[j][1]
            if B and B != A and not (B >= A) and not (B <= A):  # a true swap state (some line in, some out)
                for k in range(j + 1, len(seq)):
                    if seq[k][1] == A and seq[k][0] - seq[j][0] <= 6:
                        found = (seq[i][0], seq[j][0], seq[k][0]); break
                break
        if found: break
    if found:
        hit[a] += 1
        hits[a].append((r['task'], r['val'][:6], r['verdict'], r.get('fail'), found, 'first end', fe[0] if fe else None, 'lim', lim[r['task']]))
print({a: f'{hit[a]}/{n[a]}' for a in n})
for a in ('train', 'sasu'):
    for h in hits[a]: print(' ', a, h)
