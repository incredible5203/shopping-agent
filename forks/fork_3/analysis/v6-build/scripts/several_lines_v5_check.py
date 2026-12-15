"""fork_3 v5's receipt check (`Cairn.cart_took`) on the replica variant `several_lines` (with `race48_contract`): for one
two-goal basket of the K2 cell, each answer form forced in turn, a whole-cart write of the goals' correct listings at
counts (2, 1) and at (1, 2), served by the replica itself; the frozen v5 function judges the answer. Expected on v5:
the count form refuses the (2, 1) write (V1), the price-first form takes it by reading the price (V4), the flag form
takes it; (1, 2) is taken in every form.

usage (from private/oro): python3 -I -B forks/fork_3/analysis/v6-build/scripts/several_lines_v5_check.py AGENT_SOURCE
"""
import importlib.util
import json
import os
import sys
import types

agent = sys.argv[1]
for name in ('src', 'src.agent'):
    sys.modules[name] = types.ModuleType(name)
proxy = types.ModuleType('src.agent.proxy_client')
proxy.ProxyClient = type('P', (), {'__init__': lambda self, *a, **k: None})
sys.modules['src.agent.proxy_client'] = proxy
spec = importlib.util.spec_from_file_location('fork3_agent', agent)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

sys.path.insert(0, 'tests')
sys.path.insert(0, 'forks/fork_1')
import r20_replica_world as RW  # noqa: E402
import replica_basket as RB  # noqa: E402

os.environ['REPLICA_SHOPPER_SEED'] = '0'
store = RW.Store.get()
basket = RB.long_baskets(2, store)[0]
correct = []
for task in basket:
    orders = store.tasks[task]['labels'].get('orders') or {}
    correct.append(next(json.loads(k)[0][0] for k, v in orders.items() if v.get('category') == 'correct' and len(json.loads(k)) == 1))
print('basket', basket, 'correct listings', correct)

for form in ('counts', 'price_first', 'flag'):
    for counts in ((2, 1), (1, 2)):
        world = RB.ReplicaBasket(basket, variants=('race48_contract', 'several_lines'))
        world.several_lines_form = lambda form=form: form
        name, rows_key, id_key, count_key = RW.SEVERAL_LINE_TOOLS[world.contract_style]
        args = {rows_key: [{id_key: i, count_key: n} for i, n in zip(correct, counts)]}
        answer = world.contract_call(name, args)
        held = {row['id']: row['qty'] for row in world.trolley if row['qty'] > 0}
        cairn = m.Cairn.__new__(m.Cairn)
        cairn.schemas = {name: next(t['function']['parameters'] for t in world.tools if t['function']['name'] == name)}
        cairn.rows = {i: {} for i in correct}
        cairn.roles = {}
        cairn.left = lambda: 0
        cairn.tail = lambda: 0
        took = m.Cairn.cart_took(cairn, name, args, answer, False)
        print(f'{form:12} write {dict(zip(correct, counts))} store holds {held} v5 cart_took {took}  answer {json.dumps(answer)[:160]}')
