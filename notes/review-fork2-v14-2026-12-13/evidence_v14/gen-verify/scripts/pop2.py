"""Independent population: for each placed order in race R, build final-checkout state under BOTH v13 and v14
modules and call each version's own silent_on and need_holds(strict) on every (cart line, heard need).
Usage (cwd = work/raceR): python3 -I pop2.py R OUT.pkl"""
import sys
sys.dont_write_bytecode = True
import collections, pickle
from multiprocessing import Pool
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
E.PATHS['v14'] = '/work/_tensor/oro/private/oro/forks/fork_2/agent.py'
R = int(sys.argv[1]); OUT = sys.argv[2]
NE = pickle.load(open(f'needs{R}.pkl', 'rb'))
_, PARSED, _ = pickle.load(open(f'parsed{R}.pkl', 'rb'))
EPS = pickle.load(open(f'eps{R}.pkl', 'rb'))
ACC = collections.defaultdict(set)
for e in EPS:
    b = e['body']
    if not b or b['termination_code'] != 'placed_order':
        continue
    calls = E.calls_of(b); k = E.final_buy(calls)
    if k is not None and b['passed']:
        ACC[b['task_id']] |= set(E.cart_at(calls, k))
V = {}
def init():
    V['v13'] = E.Version('v13'); V['v14'] = E.Version('v14')
def home(task, item, secs_now):
    secs = NE[task]['sections'] or []
    allsecs = set(secs) | {s.lower() for s in secs_now if s}
    if item:
        return next((s for s in allsecs if s == item or s.startswith(item) or item.startswith(s)), None)
    if len(allsecs) == 1: return next(iter(allsecs))
    if len(secs) == 1: return secs[0]
    return None
def own(task, calls, upto, order):
    out = collections.defaultdict(list)
    for c in calls[:upto]:
        x = PARSED.get((task, c['reply'])) if c['reply'] else None
        if not x or x['ref']: continue
        h = home(task, x['item'], order)
        if h is None: continue
        need = f"{x['prop']}: {x['value']}"
        if need not in out[h]: out[h].append(need)
    return out
def work(e):
    b = e['body']; t = b['task_id']
    calls = E.calls_of(b); k = E.final_buy(calls)
    if k is None: return []
    cart = E.cart_at(calls, k)
    if not cart: return []
    res = {}
    for vn in ('v13', 'v14'):
        ver = V[vn]
        try:
            keys, ep0 = E.keys_for(ver, calls, k)
            secs = {line: (E.section_of(ep0, line) or '') for line in cart}
            order = list(dict.fromkeys(secs.values()))
            src = own(t, calls, k, order)
            items = [(s.lower(), s, sum(q for line, q in cart.items() if secs[line] == s), list(src.get(s.lower(), []))) for s in order]
            if not any(mu for _, _, _, mu in items): return []
            ep, store = E.build(ver, calls, k, items, keys=keys)
            E.set_cart(ep, cart, 0)
            owned = ep.line_items()
            d = {}
            for line in cart:
                n = owned.get(line, 0)
                if not n: continue
                for owner, need in ep.needs_now():
                    if owner != n or ':' not in need: continue
                    d[(line, need)] = (bool(ep.need_holds(line, need, True)), bool(ep.silent_on(line, need)), line in ep.full,
                                      line in ep.rows, ver.m._fact_block(ep.full.get(line) or ep.rows.get(line) or {}) is not None)
            res[vn] = d
        except Exception as ex:
            return [('ERR', t, vn, repr(ex)[:120])]
    rows = []
    for key in set(res['v13']) | set(res['v14']):
        a = res['v13'].get(key); c = res['v14'].get(key)
        rows.append(dict(race=R, family=b['family'], task=t, agent=e['agent'], run=e['run'], eid=e['eid'], passed=bool(b['passed']),
                         line=key[0], need=key[1], accepted=key[0] in ACC[t], v13=a, v14=c))
    return rows
if __name__ == '__main__':
    todo = [e for e in EPS if e['body'] and e['body']['termination_code'] == 'placed_order']
    allrows, errs = [], []
    with Pool(15, initializer=init) as pool:
        for r in pool.imap_unordered(work, todo, chunksize=4):
            for x in r:
                (errs if isinstance(x, tuple) else allrows).append(x)
    pickle.dump(allrows, open(OUT, 'wb'))
    print(f'race {R}: placed orders {len(todo)}, pairs {len(allrows)}, errors {len(errs)}', errs[:3])
