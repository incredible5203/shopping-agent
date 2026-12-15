"""fork_3 v5's receipt check on a store whose cart tool writes several lines at once, with different counts: the race
shape behind 1,542 refusals of writes the store took (receipt_breakdown.out). v4 beside it.

The agent is built by the fork's own fixture (forks/fork_3/analysis/v4-build/guard_fixtures_v4.py, `basket`): a scripted
proxy, no network, no model. The task: one red bowl (B100) and two blue cups (C200). The cart tool `set_cart` takes a
list of lines (`sku`, `qty`) and sets the whole cart, as five race worlds' tools did; the store answers with the lines
it holds.

1. The check alone: the same cart written in both orders of its lines, with the store's answer listing exactly what
   was written.
2. The model's own write through `run_calls`, then the wrap-up (`finish`): what the agent notes, what it believes the
   cart holds, and what it does at the end, while the store holds the right cart. Run twice: with the task's items
   in the order bowl, cups, and in the order cups, bowl (the wrap-up writes its own lines in the items' order).
3. The model checks out itself after its write, twice if needed.

usage (from private/oro): python3 -I -B notes/review-fork3-v5-wesley-2026-12-15/scripts/whole_cart_probe.py
"""
import json
import runpy
import sys
from pathlib import Path

FIX = 'forks/fork_3/analysis/v4-build/guard_fixtures_v4.py'
AGENTS = (('v4', 'forks/fork_3/agent_v4.py'), ('v5', 'forks/fork_3/agent_v5.py'), ('v6', 'forks/fork_3/agent.py'))


def load(agent):
    old = sys.argv
    try:
        sys.argv = [FIX, agent]
        return runpy.run_path(FIX, run_name='whole_cart_probe')
    finally:
        sys.argv = old


def fresh(f, cups_first=False):
    s = f['basket']()
    s.items[1].qty = 2
    s.request = 'Buy one red bowl and two blue cups. If unavailable, end without buying.'
    if cups_first:
        s.items = [s.items[1], s.items[0]]
        s.request = 'Buy two blue cups and one red bowl. If unavailable, end without buying.'
    tool = f['tool']('set_cart', lines={'type': 'array', 'items': {'type': 'object', 'properties': {
        'sku': {'type': 'string'}, 'qty': {'type': 'integer', 'minimum': 1}}}})
    s.tools.append(tool)
    s.schemas['set_cart'] = tool['function']['parameters']
    s.roles['cart'] = 'set_cart'
    s.cart_lines = {}
    return s


for label, agent in AGENTS:
    f = load(agent)
    print(f'=== {label}: {agent}')
    for order in ([('B100', 1), ('C200', 2)], [('C200', 2), ('B100', 1)]):
        s = fresh(f)
        lines = [{'sku': i, 'qty': q} for i, q in order]
        took = s.cart_took('set_cart', {'lines': lines}, {'lines': lines}) if hasattr(s, 'cart_took') else None
        print(f'   check alone, lines written and held {order}: taken = {took}')
    for cups_first in (False, True):
        s = fresh(f, cups_first)
        held = {}

        def write(args):
            held.clear()
            held.update({line['sku']: line['qty'] for line in args['lines']})
            return {'lines': [{'sku': i, 'qty': q} for i, q in held.items()]}, False

        bought = []

        def order(args):
            bought.append(dict(held))
            return {'accepted': True}, True

        router = f['Router'](store={'set_cart': write, 'order': order, 'decline': ({}, True)})
        f['proxy'].ProxyClient.post_verbose = router
        call = {'id': 'c1', 'function': {'name': 'set_cart', 'arguments': json.dumps({'lines': [{'sku': 'C200', 'qty': 2}, {'sku': 'B100', 'qty': 1}]})}}
        out = s.run_calls([call])
        print(f"   items {[f'{it.name} x{it.qty}' for it in s.items]}; model write C200 x2 + B100 x1 through run_calls: the store holds {held}")
        print(f'      the agent noted: cart_lines {s.cart_lines}; it believes the cart holds {s.cart_ids()}')
        print(f'      the tool result the model reads: {str(out[0][1])[:160]}')
        said = s.finish()
        print(f'      wrap-up (finish): store actions {router.actions}; bought {bought}; finished {s.finished}; said {str(said)[:160]!r}')
    s = fresh(f)
    held, bought = {}, []
    router = f['Router'](store={'set_cart': write, 'order': order, 'decline': ({}, True)})
    f['proxy'].ProxyClient.post_verbose = router
    s.run_calls([call])
    for attempt in (1, 2):
        out = s.run_calls([{'id': f'b{attempt}', 'function': {'name': 'order', 'arguments': '{}'}}])
        print(f'   the model checks out itself, attempt {attempt}: tool result {str(out[0][1])[:170]!r}; store actions {router.actions}; bought {bought}')
        if s.finished:
            break
