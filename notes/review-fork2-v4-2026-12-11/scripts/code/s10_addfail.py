import runpy, sys
H = runpy.run_path('' + __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'h.py') + '', run_name='h')
L, episode = H['L'], H['episode']
LS = [L('p-a', 'Cardigans', 1500, {'color': 'blue', 'material': 'wool'}), L('p-c', 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'}),
      L('p-h', 'Hoodies', 900, {'color': 'black'})]
items = [('cardigan', 'Cardigans', 1, ['color: blue']), ('hoodie', 'Hoodies', 1, ['color: black'])]
ep, st = episode(LS, items, budget=5000, pick='cheapest', cart=[('p-a', 1), ('p-h', 1)], add_fail=['p-c'])
said = ep.pick_swap()
print('pick_swap ->', said[:90])
print('store cart now', {k: v for k, v in st.cart.items() if v}, '| agent cart_lines', ep.cart_lines)
print([e for e in ep.trace if e.get('kind') in ('pick_swap', 'cart_refused')])
# D2 with the add refused
ep, st = episode(LS, items, budget=5000, pick='cheapest', cart=[('p-h', 1)], add_fail=['p-c'], steps=8)
print('order_proven ->', ep.order_proven('t'), '| ended', st.ended)
print(st.calls, [e for e in ep.trace if isinstance(e, dict)][-5:])
