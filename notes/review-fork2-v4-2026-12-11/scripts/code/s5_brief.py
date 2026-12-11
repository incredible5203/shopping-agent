import runpy, sys, json
H = runpy.run_path('' + __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'h.py') + '', run_name='h')
L, episode = H['L'], H['episode']
ep, st = episode([L('p-x', 'Mugs', 900, {'color': 'red'})], [('mug', 'Mugs', 1, [])], steps=30)
ep.trace.clear()
cases = [
  ('weight in pounds', 'I need a 20 pounds bag of dry dog food, grain free. My budget is $45.',
   {'items': [{'name': 'dry dog food', 'quantity': 1, 'budget': None, 'musts': ['weight: 20 pounds', 'diet: grain free']}], 'budget': 45, 'budget_scope': 'total', 'roles': {'buy': 'checkout'}}),
  ('per-unit limit, qty 2 (item budget for all units, as BRIEF asks)', 'I need two ceramic mugs, at most $10 each.',
   {'items': [{'name': 'ceramic mug', 'quantity': 2, 'budget': 20, 'musts': ['material: ceramic']}], 'budget': None, 'budget_scope': 'each', 'roles': {'buy': 'checkout'}}),
  ('per-unit limit, qty 2, single total', 'I need two ceramic mugs, at most $10 each.',
   {'items': [{'name': 'ceramic mug', 'quantity': 2, 'budget': None, 'musts': ['material: ceramic']}], 'budget': 20, 'budget_scope': 'total', 'roles': {'buy': 'checkout'}}),
  ('reference price', 'I want a desk lamp with a warm white bulb. I saw one for $35 at another shop, but I can spend up to $50.',
   {'items': [{'name': 'desk lamp', 'quantity': 1, 'budget': None, 'musts': ['light color: warm white']}], 'budget': 50, 'budget_scope': 'total', 'roles': {'buy': 'checkout'}}),
  ('legit total below an item limit', 'I need a rain jacket (up to $200) and a wool hat (up to $50), but altogether I cannot spend more than $180.',
   {'items': [{'name': 'rain jacket', 'quantity': 1, 'budget': 200, 'musts': []}, {'name': 'wool hat', 'quantity': 1, 'budget': 50, 'musts': ['material: wool']}], 'budget': 180, 'budget_scope': 'total', 'roles': {'buy': 'checkout'}}),
  ('must sentence: delivery', 'I want a blue yoga mat. It has to arrive before the weekend.',
   {'items': [{'name': 'yoga mat', 'quantity': 1, 'budget': None, 'musts': ['color: blue']}], 'budget': None, 'budget_scope': None, 'roles': {'buy': 'checkout'}, 'rules': []}),
  ('number + cents in a spec', 'A pack of 12 AA batteries; each battery has to cost under 50 cents, so the pack at most $6.',
   {'items': [{'name': 'AA batteries', 'quantity': 1, 'budget': None, 'musts': ['pack size: 12']}], 'budget': 6, 'budget_scope': 'total', 'roles': {'buy': 'checkout'}}),
]
for name, req, brief in cases:
    ep.request = req
    print('--', name)
    for c in ep.brief_conflicts(brief):
        print('   conflict:', c[:150])
    ep.no_credit = True
    out = ep.checked_brief(dict(brief), 'P')
    print('   checked budget/scope ->', out.get('budget'), out.get('budget_scope'), [e['kind'] for e in ep.trace if e.get('kind','').startswith('brief')])
    ep.trace.clear()
