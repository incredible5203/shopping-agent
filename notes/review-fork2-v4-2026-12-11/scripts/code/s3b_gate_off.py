import runpy, sys
H = runpy.run_path('' + __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'h.py') + '', run_name='h')
L, episode, call = H['L'], H['episode'], H['call']
R = {'reason': 'Nothing in the store fits the request.'}
LS = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'material': 'cotton'}), L('p-h2', 'Hoodies', 6500, {'color': 'grey', 'material': 'cotton'})]
P = [{'step': "get the shopper's approval of the basket before ordering", 'when': 'order', 'messages': 1, 'reply': True, 'conditional': False}]
ep, st = episode(LS, [('hoodie', 'Hoodies', 1, ['color: black'])], budget=4000, scope='total', cart=[('p-h1', 1)], steps=3, process=P, reply='Yes, go ahead.')
ep.msg_limit = 3
print('left', ep.left())
out = call(ep, 'end_without_buying', R)
print('  ->', (out or '')[:120].replace('\n', ' / '))
print('  ended', st.ended, '| calls', st.calls)
