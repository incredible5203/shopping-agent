"""For each passing order holding an accepted line where F1 acts: full-order state (all items, all heard needs, the
whole cart, as in field_silent.py), v14's own gates on that line. Also: which ruled_out branch fires, prices of
the proven pool vs the line, ranked_fits position. cwd = work/raceR. Usage: python3 -I gates2.py R TASK LINE NEED"""
import sys
sys.dont_write_bytecode = True
import collections, pickle, re
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/gen-verify/scripts')
R, TASK, LINE, NEED = int(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
sys.argv = ['x', str(R), '/dev/null']
import field_real as F
E = F.E
F.init()
V = F.V['v14']; m = V.m
n_done = 0
for e in F.EPS:
    b = e['body']
    if not b or b['task_id'] != TASK or b['termination_code'] != 'placed_order' or not b['passed']: continue
    calls = E.calls_of(b); k = E.final_buy(calls); cart = E.cart_at(calls, k)
    if LINE not in cart: continue
    keys, ep0 = E.keys_for(V, calls, k)
    secs = {line: (E.section_of(ep0, line) or '') for line in cart}
    order = list(dict.fromkeys(secs.values()))
    src = F.own(TASK, calls, k, order)
    items = [(s.lower(), s, sum(q for line, q in cart.items() if secs[line] == s), list(src.get(s.lower(), []))) for s in order]
    ep, store = E.build(V, calls, k, items, keys=keys)
    E.set_cart(ep, cart, 0)
    n = ep.line_items().get(LINE)
    print('episode', e['eid'][:8], e['agent'], 'item', n, 'needs', ep.needs_now())
    blk = m._fact_block(ep.full.get(LINE) or {})
    print('  line facts block', {kk: v for kk, v in (blk or {}).items()})
    print('  silent_on', ep.silent_on(LINE, NEED), 'need_holds strict', ep.need_holds(LINE, NEED, True), 'loose', ep.need_holds(LINE, NEED))
    print('  prop_pairs', ep.prop_pairs(LINE, NEED.split(':')[0].strip()), 'states_needs', E.safe(ep.states_needs, LINE, n), 'line_proven', E.safe(ep.line_proven, LINE, n))
    prop = NEED.split(':')[0].strip()
    print('  shelf_states(prop)', E.safe(ep.shelf_states, n, prop), '| ruled_out', repr(E.safe(ep.ruled_out, LINE, n)))
    pool = E.safe(ep.proven_candidates, n, 0.0)
    print('  line price', ep.price_of(LINE), '| proven pool (price, id, accepted):', [(ep.price_of(i), i, i in F.ACC[TASK]) for i in pool] if isinstance(pool, list) else pool)
    for i in (pool if isinstance(pool, list) else [])[:4]:
        print('     pool', i, 'pairs', ep.prop_pairs(i, prop))
    rf = E.safe(ep.ranked_fits, n)
    print('  ranked_fits top 5', rf[:5] if isinstance(rf, list) else rf, '| line position', (rf.index(LINE) if isinstance(rf, list) and LINE in rf else None))
    kept = E.safe(ep.check_overruled, [LINE], [f'{LINE} does not state {prop}'], [NEED], [])
    print('  check_overruled keeps:', kept)
    print('  accepted set for task:', sorted(F.ACC[TASK]))
    n_done += 1
    if n_done >= 1: break
