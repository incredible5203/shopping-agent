import runpy, sys
H = runpy.run_path('' + __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'h.py') + '', run_name='h')
L, episode = H['L'], H['episode']
LS = [L('p-a', 'Cardigans', 1500, {'color': 'blue', 'material': 'wool'}), L('p-c', 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'}),
      L('p-h', 'Hoodies', 900, {'color': 'black', 'material': 'cotton'}), L('p-h2', 'Hoodies', 1900, {'color': 'grey', 'material': 'cotton'})]
items = [('cardigan', 'Cardigans', 1, ['color: blue']), ('hoodie', 'Hoodies', 1, ['color: black'])]
ep, st = episode(LS, items, budget=5000, pick='cheapest', cart=[('p-h', 1)], add_fail=['p-c'], steps=8)
print('full', sorted(ep.full), 'basket', ep.proven_basket(), 'cands', ep.proven_candidates(1), ep.proven_candidates(2))
print('order_proven ->', ep.order_proven('t'), '| ended', st.ended)
print(st.calls)
