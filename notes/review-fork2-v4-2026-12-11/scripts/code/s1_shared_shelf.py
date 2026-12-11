import runpy, sys
H = runpy.run_path('' + __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'h.py') + '', run_name='h')
L, episode = H['L'], H['episode']
LS = [L('p-a', 'Cardigans', 1500, {'color': 'blue', 'material': 'wool'}),
      L('p-b', 'Cardigans', 1200, {'color': 'red', 'material': 'wool'}),
      L('p-c', 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'})]
items = [('cardigan', 'Cardigans', 1, ['color: blue']), ('cardigan', 'Cardigans', 1, ['color: red'])]
ep, st = episode(LS, items, budget=5000, pick='cheapest', cart=[('p-a', 1), ('p-b', 1)])
print('item_number', {i: ep.item_number(i) for i in ('p-a','p-b','p-c')})
print('named_ids', ep.named_ids(1), ep.named_ids(2))
for k in range(3):
    said = ep.pick_swap()
    print('pick_swap ->', said[:160] if said else repr(said))
    print('   cart_lines', ep.cart_lines, 'store cart', {k:v for k,v in st.cart.items() if v})
