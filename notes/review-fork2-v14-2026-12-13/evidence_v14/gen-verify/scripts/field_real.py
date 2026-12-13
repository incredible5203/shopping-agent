"""Independent replacement for the reviewer's stubbed replay. Same order/need construction as the plan's
field_silent.py, but (a) ep.searched gets the run's own search-call args (live, carry_out/call_reply record them;
the replay's feed does not), and (b) the store answers the search tool with the run's own last recorded search page
(non-empty) and the open tool with the run's recorded detail of that id if any. The agent's REAL value_search runs.
Reports silent_hold outcome at the steps left the run had and at 20 steps, per version.
cwd = work/raceR. Usage: python3 -I field_real.py R OUT.pkl"""
import sys
sys.dont_write_bytecode = True
import collections, pickle, copy
from multiprocessing import Pool
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
E.PATHS['v14'] = '/work/_tensor/oro/private/oro/forks/fork_2/agent.py'
R = int(sys.argv[1]); OUT = sys.argv[2]
NE = pickle.load(open(f'needs{R}.pkl', 'rb'))
_, PARSED, _ = pickle.load(open(f'parsed{R}.pkl', 'rb'))
EPS = pickle.load(open(f'eps{R}.pkl', 'rb'))
ACC = collections.defaultdict(set); MAXS = collections.defaultdict(int)
for e in EPS:
    b = e['body']
    if not b: continue
    MAXS[b['task_id']] = max(MAXS[b['task_id']], b['step_count'])
    if b['termination_code'] != 'placed_order': continue
    calls = E.calls_of(b); k = E.final_buy(calls)
    if k is not None and b['passed']:
        ACC[b['task_id']] |= set(E.cart_at(calls, k))
V = {}
def init():
    V['v13'] = E.Version('v13'); V['v14'] = E.Version('v14')
def home(task, item, secs_now):
    secs = NE[task]['sections'] or []
    allsecs = set(secs) | {s.lower() for s in secs_now if s}
    if item: return next((s for s in allsecs if s == item or s.startswith(item) or item.startswith(s)), None)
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
def act(ver, calls, k, cart, task, left):
    keys, ep0 = E.keys_for(ver, calls, k)
    secs = {line: (E.section_of(ep0, line) or '') for line in cart}
    order = list(dict.fromkeys(secs.values()))
    src = own(task, calls, k, order)
    items = [(s.lower(), s, sum(q for line, q in cart.items() if secs[line] == s), list(src.get(s.lower(), []))) for s in order]
    if not any(m for _, _, _, m in items): return 'no heard requirement', None
    ep, store = E.build(ver, calls, k, items, keys=keys)
    store.listings = {i: {'price': ep.price_of(i) or 0} for i in ep.rows}
    store.cart = dict(cart)
    E.set_cart(ep, cart, 0)
    ep.max_steps = ep.step + left
    srch = [c for c in calls[:k] if c['role'] == 'search' and c['obs'] is not None]
    good = []
    for c in srch:
        try:
            if ep.records_in(ep.unspelled(c['tool'], c['obs'])): good.append(c)
        except Exception:
            pass
    ep.searched = [dict(c['args']) for c in good][-8:]
    page = good[-1]['obs'] if good else None
    opens = {}
    for c in calls[:k]:
        if c['role'] in ('open', 'offer') and c['obs'] is not None:
            for v in (c['args'] or {}).values():
                if isinstance(v, str) and E.PID.match(v): opens[(c['tool'], v)] = c['obs']
    base = store.respond
    searchtool = ep.roles.get('search')
    log = []
    def respond(body):
        a = body.get('action') or {}
        nm, ar = a.get('name'), a.get('args') or {}
        log.append(nm)
        if nm == searchtool and page is not None:
            store.step += 1
            return {'observation': copy.deepcopy(page), 'finished': False, 'step': store.step}
        if nm in (ep.roles.get('open'), ep.roles.get('offer')):
            ids = [v for v in ar.values() if isinstance(v, str) and E.PID.match(v)]
            if ids and (nm, ids[0]) in opens:
                store.step += 1
                return {'observation': copy.deepcopy(opens[(nm, ids[0])]), 'finished': False, 'step': store.step}
        return base(body)
    ver.client.handler = respond
    before = {i: q for i, q in store.cart.items() if q}
    txt = E.safe(ep.silent_hold)
    after = {i: q for i, q in store.cart.items() if q}
    held = [t for t in ep.trace if isinstance(t, dict) and t.get('kind') == 'silent_search']
    info = (held[-1]['line'], held[-1]['need'], tuple(log)) if held else (None, None, tuple(log))
    if isinstance(txt, str) and txt.startswith('ERR'): return 'error: ' + txt[:80], info
    if not txt: return ('silent' if not held else 'searched, no hold'), info
    acc = 'line accepted' if info[0] in ACC[task] else 'line not accepted'
    if before != after:
        return f"moved -> {'all accepted' if all(i in ACC[task] for i in after) else 'not all accepted'} ({acc})", info
    if 'swap the line for it' in txt: return f'hold, swap advised ({acc})', info
    return f'hold, search shown ({acc})', info
def work(e):
    b = e['body']; t = b['task_id']
    calls = E.calls_of(b); k = E.final_buy(calls)
    if k is None: return None
    cart = E.cart_at(calls, k)
    if not cart: return None
    left = MAXS[t] - (calls[k]['step'] - 1)
    out = {}
    for vn in ('v13', 'v14'):
        out[vn] = (act(V[vn], calls, k, cart, t, left), act(V[vn], calls, k, cart, t, 20))
    return dict(passed=bool(b['passed']), task=t, agent=e['agent'], run=e['run'], left=left, family=b['family'], res=out)
if __name__ == '__main__':
    todo = [e for e in EPS if e['body'] and e['body']['termination_code'] == 'placed_order']
    rows = []
    with Pool(15, initializer=init) as pool:
        for r in pool.imap_unordered(work, todo, chunksize=4):
            if r: rows.append(r)
    pickle.dump(rows, open(OUT, 'wb'))
    for vn in ('v13', 'v14'):
        for j, lab in ((0, 'steps the run had'), (1, '20 steps left')):
            c = collections.Counter((('passed' if r['passed'] else 'failed'), r['res'][vn][j][0]) for r in rows)
            print(f'race {R} {vn} {lab}:', {k: v for k, v in sorted(c.items()) if k[1] not in ('silent', 'no heard requirement')})
    diff = [r for r in rows if r['res']['v13'][0][0] != r['res']['v14'][0][0] or r['res']['v13'][1][0] != r['res']['v14'][1][0]]
    print('orders whose outcome differs v13 vs v14:', len(diff))
    agg = collections.Counter((r['task'], r['family'], r['passed'], r['res']['v13'][0][0], r['res']['v14'][0][0], r['res']['v13'][1][0], r['res']['v14'][1][0], r['res']['v13'][1][1][0], r['res']['v13'][1][1][1]) for r in diff)
    for kk, v in sorted(agg.items()): print('  ', v, kk)
