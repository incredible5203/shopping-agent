"""t-683a67f0b7 (R50): the accepted line p-4179faa706bf is unread in the orders where v14 still fires. Take its detail
record from any run of the task that opened it, absorb it into the firing order's state (as fill_facts would), and
re-test need_holds / silent_on / silent_hold under v14. cwd = work/race50."""
import sys
sys.dont_write_bytecode = True
import copy, json
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/gen-verify/scripts')
sys.argv = ['x', '50', '/dev/null']
import field_real as F
E = F.E
F.init()
T, L, NEED = 't-683a67f0b7', 'p-4179faa706bf', 'capacity: at least 4 gb'
V = F.V['v14']; m = V.m
detail = None
for e in F.EPS:
    b = e['body']
    if not b or b['task_id'] != T: continue
    for c in E.calls_of(b):
        if c['role'] in ('open', 'compare', 'offer') and c['obs'] is not None and L in json.dumps(c['obs']):
            ep, _ = V.loom(E.calls_of(b), 60)
            try:
                u = ep.unspelled(c['tool'], c['obs'])
            except Exception:
                u = c['obs']
            ep.absorb(u)
            if L in ep.full:
                detail = (c['tool'], c['obs']); break
    if detail: break
print('detail found from tool', detail[0] if detail else None)
for e in F.EPS:
    b = e['body']
    if not b or b['task_id'] != T or b['termination_code'] != 'placed_order': continue
    calls = E.calls_of(b); k = E.final_buy(calls); cart = E.cart_at(calls, k)
    if L not in cart: continue
    keys, ep0 = E.keys_for(V, calls, k)
    secs = {line: (E.section_of(ep0, line) or '') for line in cart}
    order = list(dict.fromkeys(secs.values()))
    src = F.own(T, calls, k, order)
    items = [(s.lower(), s, sum(q for line, q in cart.items() if secs[line] == s), list(src.get(s.lower(), []))) for s in order]
    if not any(mu for *_, mu in items): continue
    ep, store = E.build(V, calls, k, items, keys=keys)
    E.set_cart(ep, cart, 0)
    if L in ep.full: continue
    print('order', e['agent'], 'passed', b['passed'], '| before: in full', L in ep.full, 'strict', ep.need_holds(L, NEED, True), 'silent_on', ep.silent_on(L, NEED))
    try:
        u = ep.unspelled(detail[0], copy.deepcopy(detail[1]))
    except Exception:
        u = detail[1]
    ep.absorb(u)
    blk = m._fact_block(ep.full.get(L) or {})
    print('   after absorbing the detail: in full', L in ep.full, '| block capacity-like keys', {kk: v for kk, v in (blk or {}).items() if 'capac' in kk.lower() or 'memory' in kk.lower() or 'storage' in kk.lower()})
    print('   prop_pairs', ep.prop_pairs(L, 'capacity'), '| strict', ep.need_holds(L, NEED, True), '| silent_on', ep.silent_on(L, NEED))
