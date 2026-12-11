import sys, runpy, json, copy
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
BC = runpy.run_path(str(REPO / 'forks/fork_2/checks/brief_conflicts.py'), run_name='lib')
m, client = load(sys.argv[1])
seen = 0
for run in sys.argv[2:]:
    for episode, request, brief in BC['readings'](run):
        if brief.get('budget') != 2800:
            continue
        ep, _ = LIB['episode'](m, client, [], [('x', 'X', 1, [])])
        ep.request = request
        conf = ep.brief_conflicts(brief)
        if not conf:
            continue
        seen += 1
        # The right reading: no whole-order total, each item keeps its own limit.
        right = copy.deepcopy(brief); right['budget'] = None; right['budget_scope'] = 'each'; right['items'][0]['budget'] = 2800; alt = copy.deepcopy(brief); alt['budget'] = None; alt['budget_scope'] = 'each'
        fixed = ep.budget_fields(brief, right)
        print(run.split('/')[-1], episode, '| item limits', [(i.get('name'), i.get('budget')) for i in brief['items']], '| money said', ep.money_said(), '| quoted', ep.money_sentences(brief)[:3])
        print('   conflict:', conf[0][:300])
        print('   correct re-reading (sneakers 2800, no total) adopted:', fixed is not None, '| total dropped, 2800 lost, adopted:', ep.budget_fields(brief, alt) is not None)
        print('   request money words:', [w for w in request.replace(',', ' ').split() if any(c.isdigit() for c in w)][:12])
        if seen >= 3: sys.exit()
