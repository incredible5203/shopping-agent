import runpy, sys
H = runpy.run_path('' + __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'h.py') + '', run_name='h')
L, episode, call = H['L'], H['episode'], H['call']
LS = [L('p-h1', 'Hoodies', 5500, {'color': 'black', 'material': 'cotton'}),
      L('p-k1', 'Caps', 2000, {'color': 'black', 'material': 'cotton'})]
items = [('hoodie', 'Hoodies', 1, ['color: black']), ('cap', 'Caps', 1, ['color: black'])]
R = {'reason': 'Nothing in the store fits the request.'}
for scope in ('each', 'total'):
    ep, st = episode(LS, items, budget=4000, scope=scope, pick='any', cart=[('p-h1', 1), ('p-k1', 1)], steps=6)
    has = hasattr(ep, 'proven_basket')
    print('scope', scope, 'left', ep.left(), 'cart_sound', ep.cart_sound(), 'proven_basket', ep.proven_basket() if has else 'n/a')
    out = call(ep, 'end_without_buying', R)
    print('   ->', (out or '')[:220].replace('\n',' / '))
    print('   ended', st.ended)
ep, st = episode([L('p-h1', 'Hoodies', 5500, {'color': 'black'})], [('hoodie', 'Hoodies', 1, ['color: black'])], budget=4000, scope='each', cart=[('p-h1', 1)], steps=5)
out = call(ep, 'end_without_buying', R)
print('single item, each scope ->', (out or '')[:160], st.ended)
