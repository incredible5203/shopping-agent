"""Offline cases for the check a model decline gets before it runs (H2).

Root cause (fork_2 plan, H2): a decline the model called was accepted whenever the cart itself was not sound, even
when the listings already read held a proven candidate for every item. On race 49, declining agents had already seen
every line of a correct order in 3 of 6 (`sasu_v8`) and 10 of 21 (`cruz`) declines on tasks with a known correct
order; in qualifying, the cola task's correct listing was proven by step 5 and declined at step 30.

General change: before a model decline runs, the code looks for a basket of proven candidates among the listings
read (every requirement stated and met, in stock, priced, within the budget). If every item has one, that basket is
carted and checked out instead. Without a proven candidate for every item the model's decline stands, so an
uncontradicted but unproven listing does not overturn it.

Each case builds the agent's real episode over the offline store of checks/finish.py and calls the agent's own
`sound_end` (the code a model decline call reaches). "not ended" means the decline would run as the model asked.
The last cases rebuild the three qualifying tasks whose correct ending is a decline from the replica's catalogue
(as checks/decline_tasks.py does) and require that the decline still stands.

Usage: python3 -I checks/decline_verify.py AGENT_PATH CATALOGUE_JSONL_GZ
"""
import gzip
import json
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIB = runpy.run_path(str(HERE / 'finish.py'), run_name='lib')
TASKS = runpy.run_path(str(HERE / 'decline_tasks.py'), run_name='lib')['TASKS']
L = LIB['listing']
COLA_PROVEN = L('p-v00001', 'Cola', 116, {'pack type': 'single', 'dietary needs': 'organic, healthier choice, halal'})
COLA_MULTI = L('p-v00002', 'Cola', 90, {'pack type': 'multipack', 'dietary needs': 'halal'})
TEE_PROVEN = L('p-v00003', 'T-shirts', 700, {'color': 'black', 'size': 'large'})
TEE_SILENT = L('p-v00004', 'T-shirts', 650, {'size': 'large'})
TEE_RED = L('p-v00005', 'T-shirts', 600, {'color': 'red', 'size': 'large'})
COLA_NEEDS = ['pack type: single', 'dietary needs: halal']


def cases():
    cola = ('cola', 'Cola', 1, COLA_NEEDS)
    tee = ('t-shirt', 'T-shirts', 1, ['color: black'])
    return [
        ('one item, empty cart, a proven listing read (the qualifying cola): the basket is bought', 'bought',
         dict(listings=[COLA_PROVEN, COLA_MULTI], items=[cola], budget=450), {'p-v00001': 1}),
        ('two items, one carted, the other has a proven listing read: the whole basket is bought', 'bought',
         dict(listings=[COLA_PROVEN, TEE_PROVEN, TEE_RED], items=[cola, tee], budget=2000, cart=[('p-v00001', 1)]),
         {'p-v00001': 1, 'p-v00003': 1}),
        ('two items, the second has only a listing silent on the property: the model decline stands', 'not ended',
         dict(listings=[COLA_PROVEN, TEE_SILENT], items=[cola, tee], budget=2000), None),
        ('two items, the second has only a contradicting listing: the model decline stands', 'not ended',
         dict(listings=[COLA_PROVEN, TEE_RED], items=[cola, tee], budget=2000), None),
        ('proven listings for both items, but together over the budget: the model decline stands', 'not ended',
         dict(listings=[COLA_PROVEN, TEE_PROVEN], items=[cola, tee], budget=500), None),
        ('one item whose only listing is a multipack: the model decline stands', 'not ended',
         dict(listings=[COLA_MULTI], items=[cola], budget=450), None),
    ]


def decline_task_cases(m, client, catalogue):
    entries = [json.loads(line) for line in gzip.open(catalogue)]
    records = [e['detail'] for e in entries if e.get('detail')]
    out = []
    for task, items, budget, pick in TASKS:
        shelves = {shelf for _, shelf, _, _ in items}
        listings = [r for r in records if r.get('aisle_name') in shelves and r.get('id')]
        store = LIB['Store']({r['id']: {'price': r.get('price') or 0} for r in listings})
        client.handler = store.respond
        tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '),
                                                   'parameters': {'type': 'object', 'properties': p, 'required': r}}}
                 for n, p, r in LIB['TOOLS']]
        ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': 38}, 'binding': {}}})
        ep.no_credit = True
        ep.roles = dict(LIB['ROLES'])
        ep.brief = {'roles': dict(LIB['ROLES']), 'buy_args': {}, 'refuse_args': {'reason': 'Nothing fits.'}, 'pick': pick,
                    'budget_scope': 'total', 'process': []}
        ep.budget = budget
        ep.items = [m.Item(name, shelf, qty, list(musts)) for name, shelf, qty, musts in items]
        ep.price_key, ep.stock_key = 'price', 'stock_ok'
        ep.absorb({'results': [{k: r.get(k) for k in ('id', 'name', 'aisle_name', 'price', 'stock_ok')} for r in listings]})
        for r in listings:
            ep.absorb(dict(r))
        ep.sound_end()
        ended = store.ended[0] if store.ended else 'not ended'
        out.append({'case': f'decline-correct qualifying task {task}: the model decline stands', 'want': 'not ended',
                    'got': ended, 'ok': ended != 'bought', 'cart': (store.ended or (None, {}))[1], 'error': None})
    return out


def main():
    m, client = LIB['load'](sys.argv[1])
    results = []
    for name, want, setup, lines in cases():
        ep, store = LIB['episode'](m, client, **setup)
        error = None
        try:
            ep.sound_end()
        except Exception as exc:
            error = f'{type(exc).__name__}: {exc}'[:200]
        got = store.ended[0] if store.ended else 'not ended'
        bought = {i: n for i, n in (store.ended or (None, {}))[1].items() if n > 0} if store.ended else {}
        ok = got == want and error is None and (lines is None or bought == lines)
        results.append({'case': name, 'want': want, 'got': got, 'ok': ok, 'cart': bought, 'error': error})
    if len(sys.argv) > 2:
        results += decline_task_cases(m, client, sys.argv[2])
    for r in results:
        print(('ok ' if r['ok'] else 'BAD'), r['case'], '| want', r['want'], '| got', r['got'], '|', json.dumps(r['cart']), r['error'] or '')
    print('passed', sum(r['ok'] for r in results), 'of', len(results))


if __name__ == '__main__':
    main()
