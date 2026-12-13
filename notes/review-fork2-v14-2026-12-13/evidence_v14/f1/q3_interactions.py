"""Q3: does F1 change any decision other than silent_hold's own?

1. Purity: silent_on on v13 and v14 over the Q1 grid; the episode state that silent_on can touch (trace, the
   bound_key cache `bindings`, silent_searched, full, rows, cart) is compared after the call. Any difference would be a
   side effect of the new line.
2. need_holds / proven_candidates / pick_swap / states_needs on the same episodes: identical on v13 and v14?
3. The check model: on the checkout path, which cart does check_cart (the model review) see, and in which call?
   check_cart is wrapped on the instance to log each call and the cart at that moment.
"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/f1')
import json
import runpy
import f1lib as L

BOTH = L.load_both()
Q1 = runpy.run_path(str(L.HERE / 'q1_monotonic.py'), run_name='q1lib')
A, B = 'p-aaaaaaaaaaa1', 'p-bbbbbbbbbbb2'


def state(ep):
    return json.dumps({'trace': ep.trace, 'bindings': {str(k): v for k, v in ep.__dict__.get('bindings', {}).items()},
                       'searched': sorted(map(list, ep.silent_searched)), 'full': ep.full, 'rows': ep.rows, 'cart': ep.cart_ids()}, sort_keys=True, default=str)


def part1_2():
    diffs, other, n = [], [], 0
    for fname, facts in Q1['GRID_FACTS'].items():
        if facts is None:
            continue
        for need in Q1['GRID_NEEDS']:
            got = {}
            for ver in ('v13', 'v14'):
                m, c = BOTH[ver]
                recs = {A: L.rec(A, 'Plain listing', 'Things', 100, facts), B: L.rec(B, 'Other listing', 'Things', 90, {'color': 'red', 'water resistance': 'waterproof', 'size': '10', 'fit': 'regular'})}
                ep, _ = L.build(m, c, recs, [('thing', 'Things', 1, [])], {A: 1}, told={1: [need]}, budget=500)
                before = state(ep)
                so = ep.silent_on(A, need)
                after = state(ep)
                got[ver] = {'so': so, 'side_effect': before != after, 'after': after,
                            'need_holds': (ep.need_holds(A, need), ep.need_holds(A, need, True), ep.need_holds(B, need, True)),
                            'proven': ep.proven_candidates(1), 'states_needs': (ep.states_needs(A, 1), ep.states_needs(B, 1)),
                            'pick_swap': ep.pick_swap()}
            n += 1
            if got['v13']['after'] != got['v14']['after']:
                diffs.append((fname, need))
            for k in ('need_holds', 'proven', 'states_needs', 'pick_swap'):
                if got['v13'][k] != got['v14'][k]:
                    other.append((fname, need, k, got['v13'][k], got['v14'][k]))
    print(f'1. purity: {n} grid (record, need) episodes; state after silent_on differs between v13 and v14: {len(diffs)}', diffs[:5])
    print(f'2. need_holds / proven_candidates / states_needs / pick_swap differ between v13 and v14: {len(other)}', other[:5])


def part3():
    print('3. check_cart (model review) on the checkout path; case: A "specs: Waterproof: No", B proven (pick any)')
    for ver in ('v13', 'v14'):
        m, c = BOTH[ver]
        recs = {A: L.rec(A, 'Rain Jacket classic', 'Rain Jackets', 50, {'specs': 'Waterproof: No', 'material': 'nylon', 'fit': 'regular'}),
                B: L.rec(B, 'Rain Jacket everyday', 'Rain Jackets', 60, {'water resistance': 'waterproof', 'material': 'nylon', 'fit': 'regular'})}
        ep, store = L.build(m, c, recs, [('rain jacket', 'Rain Jackets', 1, [])], {A: 1}, told={1: ['water resistance: waterproof']}, budget=500)
        ep.env.step = 6
        log = []
        inner = ep.check_cart

        def wrapped(*a, _inner=inner, _ep=ep, **k):
            log.append({'checkout_call': len(replies) + 1, 'cart': _ep.cart_ids()})
            return _inner(*a, **k)
        ep.check_cart = wrapped
        replies = []
        for i in range(4):
            if store.ended:
                break
            replies.append(str(ep.call_reply([L.CHECKOUT], 0, dict(L.CHECKOUT, id=f'c{i}'), {}))[:110].replace('\n', ' '))
        print(f'   {ver}: check_cart calls {log}; replies {replies}; ended {store.ended}')


if __name__ == '__main__':
    part1_2()
    part3()
