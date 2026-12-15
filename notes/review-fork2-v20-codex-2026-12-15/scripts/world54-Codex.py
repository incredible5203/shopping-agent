"""Partition the raw race 54 score differences by the observed store tools.

Run from private/oro with the trusted temporary pipeline directory as argument.
This is a measurement check only. It inherits the recorded cart reconstruction.
"""
from collections import Counter, defaultdict
from pathlib import Path
import pickle
import sys

fork = Path('forks/fork_2').resolve()
sys.path.insert(0, str(fork / 'analysis/e2-judge/replay'))
import engine51 as E

folder = Path(sys.argv[1])


def load(stem):
    with (folder / (stem + '.pkl')).open('rb') as f:
        return pickle.load(f)


def label(passed, term, out, ids, blocked=()):
    if not isinstance(out, tuple) or out[0] not in ('bought', 'filled'):
        return 0
    accepted = bool(out[1]) and all(i in ids and i not in blocked for i in out[1])
    return -int(term == 'declined' or not accepted) if passed else int(accepted)


def group(calls):
    names = {c['tool'] for c in calls}
    classes = {
        'CheckoutItem': {'SeekItems', 'HoldToBasket', 'BagList', 'CheckoutItem', 'RefuseRequest'},
        'buy_selection': {'set_to_cart', 'my_items', 'locate_listings', 'buy_selection', 'stand_down'},
        'orderBuy': {'itemAdd', 'summaryBag', 'itemsHunt', 'orderBuy', 'standDown'},
    }
    matches = [k for k, v in classes.items() if names & v]
    assert len(matches) == 1, names
    return matches[0]


bodies = {(e['body']['task_id'], e['agent'], e['run']): e['body'] for e in load('eps54') if e['body']}
E.learn_roles(list(bodies.values()))
E.PATHS['v20'] = str(fork / 'agent_v20.py')
reader = E.Version('v20')
cache = {}
for suffix in ('', '_task'):
    a, b = [load(f'finish_replay54_{arm}{suffix}') for arm in ('v19', 'v20')]
    assert a['per_run'].keys() == b['per_run'].keys() and a['acc'] == b['acc']
    for j in (0, 1):
        tally = defaultdict(Counter)
        for key, (passed, term, outs) in a['per_run'].items():
            old, new = outs[j], b['per_run'][key][2][j]
            if old == new:
                continue
            calls = E.calls_of(bodies[key])
            k = E.final_buy(calls)
            if k is None:
                k = next((i for i, c in enumerate(calls) if c['role'] == 'refuse'), len(calls) - 1)
            cart = E.cart_at(calls, k)
            large = sum(cart.values()) > 50
            last = next((c for c in reversed(calls[:k]) if c['tool'] in ('itemAdd', 'summaryBag')), {})
            args = last.get('args', {})
            missed = (last.get('tool') == 'itemAdd' and args.get('lineStep') == 'add' and
                      E.unwrap(last['obs']).get('went_through') is True and args.get('product') not in cart)
            if key not in cache:
                _, ep = E.keys_for(reader, calls, k)
                cache[key] = set(ep.unavailable) | set(ep.gone)
            ids = a['acc'].get(key[0], set())
            x, y = [label(passed, term, out, ids) for out in (old, new)]
            fixed_x, fixed_y = [label(passed, term, out, ids, cache[key]) for out in (old, new)]
            # The shipped refined scorer adjusts rescues only. An unavailable
            # accepted order on an originally passing run stays neutral there.
            implemented_x = fixed_x if x == 1 else x
            implemented_y = fixed_y if y == 1 else y
            tally[group(calls)].update(changed=1, initial_over_50=int(large),
                                       missed_last_add=int(missed), harms_with_missed_add=int(missed and y < x and y == -1),
                                       refined_net_delta=implemented_y - implemented_x,
                                       symmetric_net_delta=fixed_y - fixed_x,
                                       v19_neutral_to_harm=int(x == 0 and fixed_x == -1),
                                       harm_delta=int(y == -1) - int(x == -1),
                                       rescue_delta=int(y == 1) - int(x == 1), net_delta=y - x)
        for field in ('harm', 'rescue'):
            assert sum(v[field + '_delta'] for v in tally.values()) == b['counts'][j][field] - a['counts'][j][field]
        for name, counts in sorted(tally.items()):
            print('task' if suffix else 'cart', '20' if j else 'min', name, dict(counts))
