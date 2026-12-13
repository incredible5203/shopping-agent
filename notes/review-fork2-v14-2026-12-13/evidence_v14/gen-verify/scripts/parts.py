"""silent_on parts for one (task, line, need) in the first placed order holding the line (any outcome), under v13 and
v14: prop_pairs, bound_pairs, joined-text test, per-field text tests, _negated_in on joined text, per-value facts test.
cwd = work/raceR. Usage: python3 -I parts.py R TASK LINE NEED [PROBE_ID]"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/gen-verify/scripts')
R, TASK, LINE, NEED = int(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
PROBE = sys.argv[5] if len(sys.argv) > 5 else None
sys.argv = ['x', str(R), '/dev/null']
import field_real as F
E = F.E
F.init()
for e in F.EPS:
    b = e['body']
    if not b or b['task_id'] != TASK or b['termination_code'] != 'placed_order': continue
    calls = E.calls_of(b); k = E.final_buy(calls); cart = E.cart_at(calls, k)
    if LINE not in cart: continue
    for vn in ('v13', 'v14'):
        V = F.V[vn]; m = V.m
        keys, ep0 = E.keys_for(V, calls, k)
        secs = {line: (E.section_of(ep0, line) or '') for line in cart}
        order = list(dict.fromkeys(secs.values()))
        src = F.own(TASK, calls, k, order)
        items = [(s.lower(), s, sum(q for line, q in cart.items() if secs[line] == s), list(src.get(s.lower(), []))) for s in order]
        if not any(mu for *_, mu in items):
            items = [(secs[LINE].lower(), secs[LINE], cart[LINE], [NEED])]
        ep, store = E.build(V, calls, k, items, keys=keys)
        E.set_cart(ep, cart, 0)
        prop, _, value = NEED.partition(':'); prop = prop.strip(); value = m._bare_value(value).strip()
        rec = ep.full.get(LINE) or ep.rows.get(LINE) or {}
        text = ' '.join(str(v) for kk, v in rec.items() if isinstance(v, str))
        forms = (m._near_words(text), m._near_words(text, False))
        wv = m._near_words(value)
        print(vn, 'passed', b['passed'], 'agent', e['agent'], '| silent_on', ep.silent_on(LINE, NEED), '| need_holds strict', ep.need_holds(LINE, NEED, True))
        print('   prop_pairs', ep.prop_pairs(LINE, prop), '| bound_pairs', ep.bound_pairs(LINE, prop, value))
        print('   joined text _near_holds', m._near_holds(value, text), '| _negated_in(joined)', m._negated_in(wv, forms))
        print('   per top-level str field _near_holds:', {kk: m._near_holds(value, v) for kk, v in rec.items() if isinstance(v, str) and v.strip()})
        blk = m._fact_block(rec) or {}
        print('   per facts value hits:', [kk for kk, v in blk.items() if m._near_holds(value, str(v))])
        if PROBE:
            print('   PROBE', PROBE, 'prop_pairs', ep.prop_pairs(PROBE, prop), 'need_holds strict', ep.need_holds(PROBE, NEED, True), 'in proven_candidates', PROBE in (E.safe(ep.proven_candidates, ep.line_items().get(LINE) or 1, 0.0) or []))
    break
