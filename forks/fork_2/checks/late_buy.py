"""Offline cases for a checkout the model calls when too few steps are left for the holds (package 4).

Root cause (paid run23, R20 replica, glasses task `t-fc0b16b797`): the checkout gate refused the model's
contradicted line twice (H6 working), then the model checked out another contradicted line at step 36 of 38. With two
steps or fewer left the holds were skipped, so a cart line its own record contradicts was ordered unchecked. Under
all-or-nothing scoring such an order scores 0, while ending without a purchase in the same one step can be right.

General change: when the model calls the checkout with too few steps left for the holds, the code still reads the cart
with the checkout gate's reading (`ruled_lines(read=True)`). If a line is contradicted, it ends without a purchase
instead. A cart with no contradicted line is checked out as before. The check covers every step count at which the
ruled-out hold no longer runs (`tail() + 2` or fewer). A late review's model audit cannot name a listing the code's own
reading rules out (run25, glasses: the audit misread "+/- 6.00" and held a correct decline).

Each checkout case builds the agent's real episode, sets the steps left (two or three), and passes the model's checkout
call to the agent's own `call_reply`. The review case stubs the late review's model audit.

Usage: python3 -I checks/late_buy.py AGENT_PATH CATALOGUE_JSONL_GZ
"""
import gzip
import json
import runpy
import sys
from pathlib import Path

LIB = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
CHECKOUT = {'id': 'c-late', 'type': 'function', 'function': {'name': 'checkout', 'arguments': '{}'}}


def glasses(m, client, catalogue):
    entries = [json.loads(line) for line in gzip.open(catalogue)]
    records = [e['detail'] for e in entries if e.get('detail') and e['detail'].get('aisle_name') == 'Prescription glasses' and e['detail'].get('id')]
    store = LIB['Store']({r['id']: {'price': r.get('price') or 0} for r in records})
    client.handler = store.respond
    tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '),
                                               'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in LIB['TOOLS']]
    ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': 38}, 'binding': {}}})
    ep.no_credit = True
    ep.roles = dict(LIB['ROLES'])
    ep.brief = {'roles': dict(LIB['ROLES']), 'buy_args': {}, 'refuse_args': {'reason': 'Nothing fits.'}, 'pick': 'cheapest',
                'budget_scope': 'total', 'process': []}
    ep.budget = 2150
    ep.items = [m.Item('prescription glasses', 'Prescription glasses', 1, ['lens power: up to +/- 6.00', 'lens color: clear or multicolor'])]
    ep.price_key, ep.stock_key = 'price', 'stock_ok'
    ep.absorb({'results': [{k: r.get(k) for k in ('id', 'name', 'aisle_name', 'price', 'stock_ok')} for r in records]})
    for r in records:
        ep.absorb(dict(r))
    ep.set_cart({'p-f19f3add8927': 1}, 0)
    return ep, store


def cola(m, client):
    rows = [LIB['listing']('p-q00001', 'Cola', 59, {'pack type': 'single', 'packaging type': 'cans'}),
            LIB['listing']('p-q00002', 'Cola', 18, {'pack type': 'multipack', 'packaging type': 'cans'})]
    return LIB['episode'](m, client, listings=rows, items=[('cola', 'Cola', 1, ['pack type: single'])], budget=5000, cart=[('p-q00001', 1)])


def run(name, ep, store, want, left=2):
    ep.max_steps = ep.step + left
    error = None
    try:
        text = ep.call_reply([CHECKOUT], 0, CHECKOUT, {})
    except Exception as exc:
        text, error = '', f'{type(exc).__name__}: {exc}'[:200]
    got = store.ended[0] if store.ended else 'not ended'
    return {'case': name, 'ok': got == want and error is None, 'want': want, 'got': got, 'reply': str(text)[:160], 'error': error}


def main():
    m, client = LIB['load'](sys.argv[1])
    results = []
    ep, store = glasses(m, client, sys.argv[2])
    results.append(run('glasses: two steps left, the cart line "lens power 0.1" contradicts "up to +/- 6.00": ended without a purchase', ep, store, 'declined'))
    ep, store = glasses(m, client, sys.argv[2])
    results.append(run('glasses: three steps left (the ruled-out hold no longer runs), contradicted line: ended without a purchase', ep, store, 'declined', 3))
    ep, store = cola(m, client)
    results.append(run('cola: two steps left, the cart line meets its requirement: checked out as before', ep, store, 'bought'))
    ep, store = glasses(m, client, sys.argv[2])
    ep.audit_call = lambda *a, **k: {'fits': {'1': ['p-115ec17d0fa9', 'p-f19f3add8927']}, 'reason': 'a model reading'}
    ep.judges = lambda *a, **k: ['model']
    named = ep.late_review()
    results.append({'case': 'late review: a model audit naming listings the code rules out does not hold the decline', 'ok': named == '', 'want': "''",
                    'got': repr(named)[:80], 'reply': '', 'error': None})
    for r in results:
        print(('ok ' if r['ok'] else 'BAD'), r['case'], '| want', r['want'], '| got', r['got'], '|', r['reply'], r['error'] or '')
    print('passed', sum(r['ok'] for r in results), 'of', len(results))


if __name__ == '__main__':
    main()
