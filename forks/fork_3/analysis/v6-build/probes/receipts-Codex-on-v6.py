"""Reproduce the mixed-quantity whole-cart defect offline from private/oro.

Run with python3 -I -B. See history-Codex.py for the feedback data comparison.
"""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

FORK = Path('forks/fork_3')
SHAPE = ('set_selection', 'entries', 'chosen_item', 'item_amount')


def load(version, digest):
    source = FORK / (f'agent_v{version}.py' if version != 6 else 'agent.py')
    assert sha256(source.read_bytes()).hexdigest() == digest
    script = FORK / 'analysis/v4-build/guard_fixtures_v4.py'
    old = sys.argv
    try:
        sys.argv = [str(script), str(source)]
        return runpy.run_path(str(script), run_name='fixture')
    finally:
        sys.argv = old


def setup(f, shape):
    name, entries, sku, quantity = shape
    agent = f['basket']()
    props = {sku: dict(type='string'), quantity: dict(type='integer', minimum=1)}
    row = f['tool']('line', **props)['function']['parameters']
    tool = f['tool'](name, **{entries: dict(type='array', items=row)})
    agent.roles['cart'] = name
    agent.schemas[name] = tool['function']['parameters']
    return agent


def order(f, path, first, second, *, reverse=False, cap=None):
    # Historical race 50 field names with a synthetic store and two known items.
    agent = setup(f, SHAPE)
    agent.items[0].qty, agent.items[1].qty = first, second
    agent.request = f'Buy {first} red bowl(s) and {second} blue cup(s). If unavailable, end without buying.'
    agent.cart_lines = {'B100': first}
    goal = {'B100': first, 'C200': second}
    if reverse:
        goal = dict(reversed(goal.items()))
    store = agent.cart_lines.copy()
    writes, purchases = [], []

    def update(args):
        store.clear()
        for line in args['entries']:
            i, n = line['chosen_item'], line['item_amount']
            store[i] = min(n, cap) if cap else n
        writes.append([(line['chosen_item'], line['item_amount']) for line in args['entries']])
        # Always return the same canonical order, independent of write order.
        return dict(selection=[dict(id=i, item_count=store[i]) for i in sorted(store)]), False

    def buy(args):
        purchases.append(store.copy())
        return {'accepted': True}, True

    router = f['Router'](store={'set_selection': update, 'order': buy, 'decline': ({}, True)})
    f['proxy'].ProxyClient.post_verbose = router
    if path == 'finish':
        agent.finish(again=True)
    else:
        agent.place_lines(goal, agent.cart_calls(goal, []), 'B100, C200', 1)
    assert writes and dict(writes[0]) == goal
    return dict(calls=router.actions, writes=writes, recorded=agent.cart_lines, store=store,
                bought=purchases[0] if purchases else None)


fixtures = {
    'v4': load(4, 'cc58443e38c2aeb04ab8c16e40a24b23357275cd1d69e8f9c52a15b2d78debed'),
    'v5': load(5, 'e035879610416604dfb0538a5ee4e5998e8ce0aef539ddbe36a5284433f501f5'),
    'v6': load(6, 'a08512e5ed012e94ac81fba9d846eee48474a2b50d54966916d2698686380913'),
}
for path, bowls, cups, options in [
    ('finish', 1, 1, {}), ('finish', 2, 1, {}), ('finish', 1, 2, {}),
    ('place', 2, 1, {}), ('place', 2, 1, {'reverse': True}),
    ('place', 1, 2, {'cap': 1}), ('place', 1, 2, {'cap': 1, 'reverse': True}),
]:
    result = {v: order(f, path, bowls, cups, **options) for v, f in fixtures.items()}
    print(json.dumps(dict(path=path, bowls=bowls, cups=cups, options=options, **result)))
