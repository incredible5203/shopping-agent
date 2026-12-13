"""Listing-level population: every read listing of each item's shelf (named_ids & full) x each heard need of the
item, deduped by (task, listing, need). v14 silent_on called directly; v13's silent_on is the v13 expression
(precondition and not joined-text hit), which the diff makes exact. Records F1 flips and the block keys that hit.
cwd = work/raceR. Usage: python3 -I lpop2.py R OUT.pkl"""
import sys
sys.dont_write_bytecode = True
import collections, pickle, re
from multiprocessing import Pool
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/gen-verify/scripts')
R = int(sys.argv[1]); OUT = sys.argv[2]
sys.argv = ['x', str(R), '/dev/null']
import field_real as F
E = F.E
V = {}
def init():
    V['v14'] = E.Version('v14')
def work(e):
    b = e['body']; t = b['task_id']; ver = V['v14']; m = ver.m
    calls = E.calls_of(b); k = E.final_buy(calls)
    if k is None: return []
    cart = E.cart_at(calls, k)
    if not cart: return []
    try:
        keys, ep0 = E.keys_for(ver, calls, k)
        secs = {line: (E.section_of(ep0, line) or '') for line in cart}
        order = list(dict.fromkeys(secs.values()))
        src = F.own(t, calls, k, order)
        items = [(s.lower(), s, sum(q for line, q in cart.items() if secs[line] == s), list(src.get(s.lower(), []))) for s in order]
        if not any(mu for *_, mu in items): return []
        ep, store = E.build(ver, calls, k, items, keys=keys)
        E.set_cart(ep, cart, 0)
    except Exception as ex:
        return [('ERR', repr(ex)[:80])]
    out = []
    for n in range(1, len(ep.items) + 1):
        ids = [i for i in ep.named_ids(n) if i in ep.full]
        for owner, need in ep.needs_now():
            if owner != n or ':' not in need: continue
            prop, _, value = need.partition(':'); prop = prop.strip(); value = m._bare_value(value).strip()
            for i in ids:
                try:
                    strict = ep.need_holds(i, need, True)
                    s14 = ep.silent_on(i, need)
                    pre = bool(value) and not ep.prop_pairs(i, prop) and not ep.bound_pairs(i, prop, value)
                    rec = ep.full.get(i) or {}
                    text = ' '.join(str(v) for kk, v in rec.items() if isinstance(v, str))
                    s13 = pre and not m._near_holds(value, text)
                    blk = m._fact_block(rec) or {}
                    hits = tuple(kk for kk, v in blk.items() if m._near_holds(value, str(v)))
                except Exception as ex:
                    out.append(('ERR', repr(ex)[:80])); continue
                out.append(dict(race=R, family=b['family'], task=t, listing=i, need=need, strict=bool(strict), s13=bool(s13), s14=bool(s14),
                                hits=hits, in_cart=i in cart, accepted=i in F.ACC[t], top=tuple(kk for kk, v in rec.items() if isinstance(v, str) and value and m._near_holds(value, v))))
    return out
if __name__ == '__main__':
    todo = [e for e in F.EPS if e['body'] and e['body']['termination_code'] == 'placed_order']
    seen = {}; errs = 0
    with Pool(15, initializer=init) as pool:
        for r in pool.imap_unordered(work, todo, chunksize=4):
            for x in r:
                if isinstance(x, tuple): errs += 1; continue
                key = (x['task'], x['listing'], x['need'])
                old = seen.get(key)
                if old is None: seen[key] = x
                else:
                    old['in_cart'] |= x['in_cart']
                    if old['s14'] != x['s14'] or old['s13'] != x['s13']: old['unstable'] = True
    pickle.dump(list(seen.values()), open(OUT, 'wb'))
    print('race', R, 'distinct (task, listing, need)', len(seen), 'errors', errs)
