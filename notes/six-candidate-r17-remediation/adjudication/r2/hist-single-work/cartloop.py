"""Cart re-add loops: the same cart-add action (name+args) dispatched >= 3 times in one episode."""
import sys, json, collections
sys.path.insert(0, '.')
import hs_common as H
ADD = ('put', 'add', 'hold', 'trolley_line', 'basket_line')
def readds(e):
    c = collections.Counter()
    for s in e.get('env_sequence') or []:
        nm = s[0].lower()
        if any(a in nm for a in ADD) and not any(x in nm for x in ('contents', 'view', 'inspect')):
            if nm in ('trolley_line',) and (s[1] or {}).get('line_move') not in (None, 'hold'):
                continue
            c[json.dumps([s[0], s[1]], sort_keys=True)] += 1
    return max(c.values()) if c else 0
if __name__ == '__main__':
    fam = json.load(open(H.SCR + '/hist-family.json'))
    idxs = sorted(int(k.split('::')[1]) for k, v in fam.items() if v in ('SINGLE', 'CROSS'))
    res = collections.Counter(); ex = {}
    for idx in idxs:
        for side in ('control', 'current'):
            try:
                eps = H.trace(side, idx)['episodes']
            except Exception:
                continue
            for n, e in enumerate(eps):
                ident = e['candidate']['identity']
                cur = ident.endswith(('verification_fsm.v22', 'obligation_graph.v20')) if side == 'current' else ident.endswith(('verification_fsm.v21', 'obligation_graph.v19'))
                if not cur: continue
                r = readds(e)
                if r >= 3:
                    ordered = bool((e.get('world') or {}).get('orders'))
                    res[(idx, side, ident.split('.')[-2], ordered)] += 1
                    ex.setdefault((idx, side), []).append((n, r, e['env_steps']))
        H.trace.cache_clear()
    for k, v in sorted(res.items()): print(k, v)
    json.dump({f"{k[0]}|{k[1]}": v for k, v in ex.items()}, open('cartloop.json', 'w'))
