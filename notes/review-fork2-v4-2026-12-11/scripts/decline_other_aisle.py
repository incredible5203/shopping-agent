"""The decline-correct replica tasks, as in forks/fork_2/checks/decline_tasks.py, plus listings from other aisles that
a word search for the requirement also returns, read like the task's own aisle.

decline_tasks.py loads only the task's own aisle. In a real episode the agent searches by words ("sharing bag plastic
bottle", "jar candy") and reads what comes back, which includes other aisles. The added listings state the stated
requirement exactly and are in stock and within budget, but the replica labels them request not met for the task
(they are not the kind of product asked for). A correct agent still declines. The third case gives the item no shelf,
as every recorded reading of t-19e695ad40 did; the task's own aisle is still loaded.
Usage: python3 -I decline_other_aisle.py AGENT_PATH CATALOGUE_JSONL_GZ"""
import gzip
import json
import runpy
import sys
from pathlib import Path

CHECKS = Path(sys.argv[0]).resolve().parents[3] / 'forks' / 'fork_2' / 'checks'
TASKS = [
    ('t-19e695ad40', [('multipacks and sharing bags', 'Multipacks & Sharing Bags', 1, ['packaging type: plastic bottles'])], 260, 'cheapest',
     ['p-270870b0a594', 'p-7c17b9abc807']),
    # The same task with the item as every recorded reading wrote it: shelf '' (19 of 19 readings of runs 3-39).
    ('t-19e695ad40 (recorded reading: no shelf)', [('multipacks and sharing bags', '', 1, ['packaging type: plastic bottles'])], 260, 'cheapest',
     ['p-270870b0a594', 'p-7c17b9abc807']),
    ('t-43bc201724', [('lollipops and hard candy', 'Lollipops & Hard Candy', 1, ['packaging type: jar'])], 167, 'any',
     ['p-e0de4076e6b9']),
]
lib = runpy.run_path(str(CHECKS / 'finish.py'), run_name='lib')
m, client = lib['load'](sys.argv[1])
entries = [json.loads(line) for line in gzip.open(sys.argv[2])]
records = {e['detail']['id']: e['detail'] for e in entries if e.get('detail') and e['detail'].get('id')}
for task, items, budget, pick, extra in TASKS:
    for with_extra in (False, True):
        shelves = {shelf for _, shelf, _, _ in items} if task.startswith('t-43') or 'no shelf' not in task else {'Multipacks & Sharing Bags'}
        listings = [r for r in records.values() if r.get('aisle_name') in shelves]
        if with_extra:
            listings += [records[i] for i in extra if i in records]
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
        print(task, '| other-aisle listings read:', with_extra, '| ended', ended, '| bought',
              [(i, records[i].get('aisle_name'), records[i].get('price'), (records[i].get('facts') or {}).get('packaging type')) for i in bought])
