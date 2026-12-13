"""Why does the unstubbed replay's silent_hold return '' on t-c2390a031d / t-5f773bdbce under v13?
Build the passing orders' checkout state (as field_silent.py, 20 steps left) and trace value_search.
cwd = work/raceR. Usage: python3 -I vs_probe.py R TASK"""
import sys
sys.dont_write_bytecode = True
import collections, pickle
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
R = int(sys.argv[1]); TASK = sys.argv[2]
NE = pickle.load(open(f'needs{R}.pkl', 'rb'))
_, PARSED, _ = pickle.load(open(f'parsed{R}.pkl', 'rb'))
EPS = pickle.load(open(f'eps{R}.pkl', 'rb'))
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
V = E.Version('v13')
done = 0
for e in EPS:
    b = e['body']
    if not b or b['task_id'] != TASK or b['termination_code'] != 'placed_order': continue
    calls = E.calls_of(b); k = E.final_buy(calls)
    if k is None: continue
    cart = E.cart_at(calls, k)
    keys, ep0 = E.keys_for(V, calls, k)
    secs = {line: (E.section_of(ep0, line) or '') for line in cart}
    order = list(dict.fromkeys(secs.values()))
    src = own(TASK, calls, k, order)
    items = [(s.lower(), s, sum(q for line, q in cart.items() if secs[line] == s), list(src.get(s.lower(), []))) for s in order]
    if not any(m for _, _, _, m in items): continue
    ep, store = E.build(V, calls, k, items, keys=keys)
    store.listings = {i: {'price': ep.price_of(i) or 0} for i in ep.rows}
    store.cart = dict(cart)
    E.set_cart(ep, cart, 0)
    ep.max_steps = ep.step + 20
    print('passed', b['passed'], 'cart', cart, 'needs', ep.needs_now())
    print('  roles search', ep.roles.get('search'), 'schema', ep.schemas.get(ep.roles.get('search')))
    print('  value_template', E.safe(ep.value_template))
    print('  left', ep.left(), 'tail', ep.tail(), 'value_room', ep.limits.value_room, 'store_mode', getattr(ep, 'store_mode', None))
    for n in range(1, len(ep.items) + 1):
        print('  value_words', n, E.safe(ep.value_words, n))
    orig = ep.value_search
    def traced(numbers, swap=None):
        r = orig(numbers, swap)
        print('  value_search(', numbers, swap, ') ->', repr(r)[:300], '| store calls', store.calls)
        return r
    ep.value_search = traced
    txt = E.safe(ep.silent_hold)
    print('  silent_hold ->', repr(txt)[:300])
    print('  trace', [t for t in ep.trace if isinstance(t, dict) and t.get('kind') in ('silent_search',)])
    done += 1
    if done >= int(sys.argv[3] if len(sys.argv) > 3 else 2): break
