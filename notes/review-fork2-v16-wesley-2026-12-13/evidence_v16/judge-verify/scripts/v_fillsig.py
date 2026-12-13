"""Shape-2 signature (decline-fill candidate), every agent, races 50-52: a cart write that fills an empty cart, the next
cart event an empty write, then a refuse call, all within 4 consecutive steps; and whether it ended with no order.
Signature only (bodies do not show who wrote). Empty-aware states."""
import sys, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/scripts')
import g1load as L, v_rc as RC
G = L.G
for race in (50, 51, 52):
    runs = L.load(race)
    per = collections.defaultdict(collections.Counter); ex = []
    for r in runs:
        b = r['_raw']
        ev = []  # (si, kind, state)
        cart = {}
        for si, s in enumerate(b['steps']):
            for ci, (t, a, o) in enumerate(s['calls']):
                call = {'tool_name': t, 'args': a, 'observation': o}
                got = G.cart_of(call)
                prev = frozenset(i for i, q in cart.items() if q > 0)
                if got is not None:
                    if '_update' in got:
                        i, q = got['_update']; cart = dict(cart, **{i: q})
                    else: cart = got
                    ev.append((si, 'w', prev, frozenset(i for i, q in cart.items() if q > 0)))
                elif RC.empty_write(a, o):
                    cart = {}; ev.append((si, 'w', prev, frozenset()))
                rl = G.role_of(call)
                if rl in ('buy', 'refuse'): ev.append((si, rl, None, None))
        hit = False
        for k in range(len(ev) - 2):
            a1, a2, a3 = ev[k], ev[k+1], ev[k+2]
            if a1[1] == 'w' and not a1[2] and a1[3] and a2[1] == 'w' and not a2[3] and a3[1] == 'refuse' and a3[0] - a1[0] <= 3:
                hit = True
        per[r['agent']]['runs'] += 1
        per[r['agent']]['sig'] += hit
        per[r['agent']]['sig & no order'] += hit and r['term'] == 'no_final_order'
        if hit and r['agent'] in ('train', 'sasu_v8'): ex.append((r['agent'], r['task'], r['validator'], r['world'][:8], r['term'], r['passed']))
    print(f'== race {race}')
    for a in ('train', 'sasu_v8'): print(f'   {a}: {dict(per[a])}')
    f = sorted(per[a]['sig'] for a in per if a not in ('train', 'sasu_v8'))
    fn = sum(per[a]['sig & no order'] for a in per if a not in ('train', 'sasu_v8'))
    print(f'   field sig per agent {f}; field sig & no order total {fn}')
    for e in ex: print('   ', e)
