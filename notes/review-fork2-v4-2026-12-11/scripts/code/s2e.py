import runpy, sys
H = runpy.run_path('' + __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'h.py') + '', run_name='h')
L, episode, call = H['L'], H['episode'], H['call']
R = {'reason': 'Nothing in the store fits the request.'}
LS = [L('p-h1', 'Hoodies', 5500, {'color': 'black', 'material': 'cotton'}), L('p-h2', 'Hoodies', 6500, {'color': 'grey', 'material': 'cotton'})]
ep, st = episode(LS, [('hoodie', 'Hoodies', 1, ['color: black'])], budget=4000, scope='each', cart=[('p-h1', 1)], steps=5)
print('left', ep.left(), 'basket', ep.proven_basket() if hasattr(ep,'proven_basket') else 'n/a')
out = call(ep, 'end_without_buying', R)
print('->', (out or '')[:160], st.ended)
