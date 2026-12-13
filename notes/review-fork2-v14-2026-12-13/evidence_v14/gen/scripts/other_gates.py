"""Q4: for the F1 cases, what v14's OTHER requirement gates say about the same line (they share need_holds /
prop_pairs, i.e. the key-name assumption F1 does not touch): states_needs, line_proven, near_need gap, ruled_out,
proven_candidates for the item, and whether a cart-review problem naming the need would be overruled.
Usage (in a replay work dir): python3 -I other_gates.py RACE TASK LINE 'prop: value'"""
import sys
sys.dont_write_bytecode = True
import pickle
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
E.PATHS['v14'] = '/work/_tensor/oro/private/oro/forks/fork_2/agent.py'
race, task, line, need = int(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
EPS = pickle.load(open(f'eps{race}.pkl', 'rb'))
V = E.Version('v14')
for e in EPS:
    b = e['body']
    if not b or b['task_id'] != task or b['termination_code'] != 'placed_order' or not b['passed']:
        continue
    calls = E.calls_of(b)
    k = E.final_buy(calls)
    cart = E.cart_at(calls, k) if k is not None else {}
    if line not in cart:
        continue
    keys, ep0 = E.keys_for(V, calls, k)
    sec = E.section_of(ep0, line) or ''
    ep, store = E.build(V, calls, k, [(sec.lower(), sec, cart[line], [need])], keys=keys)
    E.set_cart(ep, {line: cart[line]}, 0)
    print('episode', e['eid'], e['agent'], 'passed', b['passed'])
    print('  silent_on', ep.silent_on(line, need), '| need_holds strict', ep.need_holds(line, need, True), '| need_holds loose', ep.need_holds(line, need))
    print('  states_needs', E.safe(ep.states_needs, line, 1), '| line_proven', E.safe(ep.line_proven, line, 1))
    print('  near_need gap', E.safe(ep.near_need, line, 1, False, True), '| ruled_out', repr(E.safe(ep.ruled_out, line, 1)))
    pool = E.safe(ep.proven_candidates, 1, 0.0)
    print('  proven_candidates for the item', pool[:6] if isinstance(pool, list) else pool, '| line among them', isinstance(pool, list) and line in pool)
    prop = need.split(':')[0]
    kept = E.safe(ep.check_overruled, [line], [f'{line} does not state {prop}'], [need], [])
    print('  check_overruled keeps a review problem naming the need:', kept)
    break
