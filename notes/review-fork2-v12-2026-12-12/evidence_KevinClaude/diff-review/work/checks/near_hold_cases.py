"""Offline cases for v1's near hold, on the lines it held in the paid runs (agent_v2 plan, D).

`analysis/tools/near_hold_audit.py` looked up every near hold recorded in paid runs 1-34 in the replica's empirical
labels. 13 holds, all in runs 3-18, were on 8 distinct line and requirement pairs:
- six held a line that real episodes label correct (or not the best option): wrong holds;
- two held a line labelled request not met: right holds.

This replays each pair on the agent's real episode, built on the qualifying replica's catalogue records of the line's
aisle. The agent must find a near gap (and so hold) on the two right pairs and on none of the six wrong ones.

Usage: python3 -I checks/near_hold_cases.py AGENT_PATH CATALOGUE_JSONL_GZ
"""
import runpy
import sys
from pathlib import Path

CK = runpy.run_path(str(Path(__file__).with_name('check_overrule.py')), run_name='lib')
LIB = CK['LIB']
catalog = CK['records'](sys.argv[2])
m, client = LIB['load'](sys.argv[1])
CASES = [('t-9dd842ad5e (run03, run10)', 'winter boots', ['pattern: embroidery'], 'p-a104c894276b', False),
         ('t-3254025544 (run03, run14, run18)', 'cola', ['pack type: single can or single bottle'], 'p-69b1d52e8e6e', False),
         ('t-3254025544 (run16)', 'cola', ['pack type: one can or one bottle'], 'p-69b1d52e8e6e', False),
         ('basket (run07)', 'tea', ['pack type: large serve pack'], 'p-19e2a107e709', False),
         ('basket (run08)', 'pants', ['material: 100% cotton, nothing blended'], 'p-f1dd99609db5', False),
         ('basket (run08), not the best option', 'pants', ['material: 100% cotton, nothing blended'], 'p-8a1e961fc50a', False),
         ('basket (run17, run18)', 'dress', ['style: elegant'], 'p-1c4dc8952128', True),
         ('t-a9bf915ffc (run03)', 'sweatshirt or hoodie', ['size: large'], 'p-c91432291428', True)]
good = 0
for task, item, musts, line, hold in CASES:
    if line not in catalog:
        print(task, line, 'not in catalogue'); continue
    aisle = catalog[line].get('aisle_name')
    shelf = [r for r in catalog.values() if r.get('aisle_name') == aisle]
    store = LIB['Store']({r['id']: {'price': r.get('price') or 0} for r in shelf})
    client.handler = store.respond
    tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '), 'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in LIB['TOOLS']]
    ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': 38}, 'binding': {}}})
    ep.no_credit = True
    ep.roles = dict(LIB['ROLES'])
    ep.brief = {'roles': dict(LIB['ROLES']), 'buy_args': {}, 'refuse_args': {}, 'pick': 'any', 'budget_scope': 'total', 'process': []}
    ep.budget = 100000
    ep.items = [m.Item(item, aisle, 1, list(musts))]
    ep.price_key, ep.stock_key = 'price', 'stock_ok'
    ep.absorb({'results': [{k: r.get(k) for k in ('id', 'name', 'aisle_name', 'price', 'stock_ok')} for r in shelf]})
    for r in shelf:
        ep.absorb(dict(r))
    ep.set_cart({line: 1}, 0)
    gap = ep.near_need(line, 1, False, True)
    ok = (gap is not None) == hold
    good += ok
    print('ok ' if ok else 'BAD', task, line, musts[0], '| want', 'a hold' if hold else 'no hold', '| near gap:', gap)
print('passed', good, 'of', len(CASES))
