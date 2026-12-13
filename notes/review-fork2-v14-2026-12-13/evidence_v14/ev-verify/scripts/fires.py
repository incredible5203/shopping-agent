"""Independent recount for EV-1/EV-4/EV-6/EV-7 on the E2 race replay (races 49-51). For each placed order: v13 and
v14 silent_hold at the run's own steps left, at own+5 (sensitivity: MAXS is the observed max step count, a lower
bound on the real limit), and at 20 steps left. Records every silent_search trace event (fires, including those
that return '' because the replay's search pages are empty), cart moves, and every need on which v13's and v14's
silent_on differ (with the fact key that matched in v14).
Run in a replay work dir: python3 -I fires.py RACE"""
import sys
sys.dont_write_bytecode = True
import collections, importlib.util, pickle
from multiprocessing import Pool
RACE = sys.argv[1]
sys.argv = ['field_silent.py', RACE, 'v13', 'v14=/work/_tensor/oro/private/oro/forks/fork_2/agent.py']
spec = importlib.util.spec_from_file_location('fs', '/work/_tensor/oro/private/oro/forks/fork_2/analysis/v14-candidates/field_silent.py')
fs = importlib.util.module_from_spec(spec); spec.loader.exec_module(fs)
E = fs.E
VS = {}

def init():
    for v in ('v13', 'v14'):
        VS[v] = E.Version(v)

def one(v, calls, k, cart, t, left):
    fs.V = VS[v]
    ep, store, items = fs.build(calls, k, cart, t, left)
    if not any(m for _, _, _, m in items):
        return None
    before = {i: q for i, q in store.cart.items() if q}
    n0 = len(ep.trace)
    txt = E.safe(ep.silent_hold)
    after = {i: q for i, q in store.cart.items() if q}
    ev = tuple((x.get('line'), x.get('need'), x.get('best'), bool(x.get('moved'))) for x in ep.trace[n0:] if x.get('kind') == 'silent_search')
    return ev, (before != after), tuple(sorted(set(after) - set(before))), bool(txt) and not str(txt).startswith('ERR')

def diffs(calls, k, cart, t):
    out = []
    fs.V = VS['v14']
    ep4, _, items = fs.build(calls, k, cart, t, 20)
    fs.V = VS['v13']
    ep3, _, _ = fs.build(calls, k, cart, t, 20)
    owned = {}
    for n, (_, s, _, needs) in enumerate(items, 1):
        for line in cart:
            if (E.section_of(ep4, line) or '').lower() == s.lower() or len(items) == 1:
                for need in needs:
                    if ':' not in need:
                        continue
                    a = E.safe(ep3.silent_on, line, need); b = E.safe(ep4.silent_on, line, need)
                    if a is True and b is False:
                        rec = ep4.full.get(line) or ep4.rows.get(line) or {}
                        val = VS['v14'].m._bare_value(need.split(':', 1)[1]).strip()
                        keys = [kk for kk, vv in (VS['v14'].m._fact_block(rec) or {}).items() if VS['v14'].m._near_holds(val, str(vv))]
                        out.append((line, need, tuple(keys), E.safe(ep3.need_holds, line, need, True)))
    return out

def work(e):
    b = e['body']; t = b['task_id']
    calls = E.calls_of(b); k = E.final_buy(calls)
    if k is None:
        return None
    cart = E.cart_at(calls, k)
    if not cart:
        return None
    left = fs.MAXS[t] - (calls[k]['step'] - 1)
    r = {}
    for v in ('v13', 'v14'):
        for mode, L in (('own', left), ('own+5', left + 5), ('20', 20)):
            r[(v, mode)] = one(v, calls, k, cart, t, L)
    return dict(passed=b['passed'], task=t, agent=e['agent'], run=e['run'], left=left, r=r, diffs=diffs(calls, k, cart, t))

if __name__ == '__main__':
    todo = [e for e in fs.EPS if e['body'] and e['body']['termination_code'] == 'placed_order']
    with Pool(14, initializer=init) as pool:
        res = [x for x in pool.imap_unordered(work, todo, chunksize=4) if x]
    pickle.dump(res, open(f'fires{RACE}.pkl', 'wb'))
    print(f'race {RACE}: orders {len(todo)} replayed {len(res)}')
    for mode in ('own', 'own+5', '20'):
        for v in ('v13', 'v14'):
            c = collections.Counter(); tasks = collections.defaultdict(set); mv = collections.Counter()
            for x in res:
                o = x['r'][(v, mode)]
                if o and o[0]:
                    p = 'passed' if x['passed'] else 'failed'
                    c[p] += 1; tasks[p].add(x['task'])
                    if o[1]: mv[p] += 1
            print(f'  {mode:6s} {v}: orders with a fire passed {c["passed"]} ({len(tasks["passed"])} tasks) failed {c["failed"]} ({len(tasks["failed"])} tasks); moved passed {mv["passed"]} failed {mv["failed"]}')
    # passed orders whose fire is removed by v14 at 20 steps, and whether outcome differs
    rem = collections.defaultdict(list); new14 = []
    for x in res:
        a, b = x['r'][('v13', '20')], x['r'][('v14', '20')]
        ea = a[0] if a else (); eb = b[0] if b else ()
        if set(eb) - set(ea):
            new14.append((x['task'], x['agent'], x['run'], eb))
        if ea and not eb:
            rem[('passed' if x['passed'] else 'failed', x['task'])].append((x['agent'], x['run'], x['left'], a[1], a[2]))
    print('  v14 fire events not in v13 (20 steps):', new14[:5], len(new14))
    for key in sorted(rem):
        L = rem[key]
        print('  removed fire', key, 'orders', len(L), 'moved', sum(z[3] for z in L), 'left', sorted(z[2] for z in L), 'targets', collections.Counter(z[4] for z in L).most_common(3))
    dd = collections.Counter((d[1], d[2], d[3]) for x in res for d in x['diffs'])
    print('  silent_on v13 True -> v14 False (need, matched fact keys, v13 need_holds):')
    for key, n in dd.most_common():
        print('    ', n, key)
