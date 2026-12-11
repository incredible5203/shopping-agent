import sys, runpy, json, copy
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
BC = runpy.run_path(str(REPO / 'forks/fork_2/checks/brief_conflicts.py'), run_name='lib')
m, client = load(sys.argv[1])
for episode, request, brief in BC['readings'](sys.argv[2]):
    if brief.get('budget') != 2800:
        continue
    ep, _ = LIB['episode'](m, client, [], [('x', 'X', 1, [])])
    ep.request = request
    # A re-reading that resolves the conflict correctly but lists the items in another order.
    again = copy.deepcopy(brief); again['budget'] = None; again['budget_scope'] = 'each'
    items = again['items']; items[0]['budget'] = 2800
    again['items'] = [items[1], items[0]] + items[2:]
    fixed = ep.budget_fields(brief, again)
    print('re-reading in another item order adopted:', fixed is not None)
    if fixed:
        print('   adopted item limits:', [(i.get('name'), i.get('budget')) for i in fixed['items']])
        print('   re-reading said:    ', [(i.get('name'), i.get('budget')) for i in again['items']])
    break
