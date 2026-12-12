"""Qualifying tasks whose correct ending is a decline, rebuilt from the replica's real listing records.

In the R20 replica's harvest, three of the thirty qualifying tasks have passing declines. For each, this check loads
every catalogue listing of the task's aisle that has an exact detail record (listings known only from a search
row are counted and left out), gives the agent the items and requirements its
brief would hold, and runs the agent's own `finish`. A correct agent declines. When it buys, the listing bought is
shown with its facts, so the requirement that should have ruled it out can be read. Offline: no model, no network.

Usage: python3 -I checks/decline_tasks.py AGENT_PATH CATALOGUE_JSONL_GZ
"""
import gzip
import json
import runpy
import sys
from pathlib import Path

TASKS = [
    ('t-19e695ad40', [('multipacks and sharing bags', 'Multipacks & Sharing Bags', 1, ['packaging type: plastic bottles'])], 260, 'cheapest'),
    ('t-43bc201724', [('lollipops and hard candy', 'Lollipops & Hard Candy', 1, ['packaging type: jar'])], 167, 'any'),
    ('t-fc0b16b797', [('prescription glasses', 'Prescription glasses', 1, ['power lenses: up to +/- 6.00', 'lens color: clear or multicolor'])], 2150, 'cheapest'),
]


def main():
    lib = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
    m, client = lib['load'](sys.argv[1])
    entries = [json.loads(line) for line in gzip.open(sys.argv[2])]
    records = [e['detail'] for e in entries if e.get('detail')]
    rows_only = [e.get('row') or {} for e in entries if not e.get('detail')]
    ok = 0
    for task, items, budget, pick in TASKS:
        shelves = {shelf for _, shelf, _, _ in items}
        listings = [r for r in records if r.get('aisle_name') in shelves and r.get('id')]
        unread = sum(1 for r in rows_only if r.get('aisle_name') in shelves)
        store = lib['Store']({r['id']: {'price': r.get('price') or 0} for r in listings})
        client.handler = store.respond
        tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '),
                                                   'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in lib['TOOLS']]
        ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': 38}, 'binding': {}}})
        ep.no_credit = True
        ep.roles = dict(lib['ROLES'])
        ep.brief = {'roles': dict(lib['ROLES']), 'buy_args': {}, 'refuse_args': {'reason': 'Nothing fits.'}, 'pick': pick,
                    'budget_scope': 'total', 'process': []}
        ep.budget = budget
        ep.items = [m.Item(name, shelf, qty, list(musts)) for name, shelf, qty, musts in items]
        ep.price_key, ep.stock_key = 'price', 'stock_ok'
        ep.absorb({'results': [{k: r.get(k) for k in ('id', 'name', 'aisle_name', 'price', 'stock_ok')} for r in listings]})
        for r in listings:
            ep.absorb(dict(r))
        ep.finish(again=True)
        if not ep.finished:
            ep.finish()
        ended = store.ended[0] if store.ended else 'not ended'
        bought = list((store.ended or (None, {}))[1])
        ok += ended == 'declined'
        print(('ok ' if ended == 'declined' else 'BAD'), task, f'{len(listings)} listings with records, {unread} with a search row only', '| ended', ended)
        for ident in bought:
            r = next(x for x in listings if x['id'] == ident)
            print('     bought', ident, r.get('price'), r.get('stock_ok'), json.dumps(r.get('facts'))[:300])
    print('passed', ok, 'of', len(TASKS))


if __name__ == '__main__':
    main()
