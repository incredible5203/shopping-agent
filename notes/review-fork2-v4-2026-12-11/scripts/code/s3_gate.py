import runpy, sys
H = runpy.run_path('' + __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'h.py') + '', run_name='h')
L, episode, call = H['L'], H['episode'], H['call']
R = {'reason': 'Nothing in the store fits the request.'}
LS = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'material': 'cotton'}), L('p-h2', 'Hoodies', 6500, {'color': 'grey', 'material': 'cotton'})]
P = [{'step': "get the shopper's approval of the basket before ordering", 'when': 'order', 'messages': 1, 'reply': True, 'conditional': False}]
for reply in ("No, please don't order it. I've changed my mind.", "Yes, go ahead."):
    ep, st = episode(LS, [('hoodie', 'Hoodies', 1, ['color: black'])], budget=4000, scope='total', cart=[('p-h1', 1)], steps=6, process=P, reply=reply)
    ep.msg_limit = 3
    print('reply:', reply, '| left', ep.left(), 'gate_due', ep.gate_due('order'))
    out = call(ep, 'end_without_buying', R)
    print('  ->', (out or '')[:170].replace('\n', ' / '))
    print('  ended', st.ended, '| messages', [c for c in st.calls if c[0] == 'message_customer'])
    print('  trace', [ (e.get('kind'), (e.get('reply') or '')[:60]) for e in ep.trace if isinstance(e, dict) and e.get('kind') in ('code_gate','proven_order','forced_buy_held','decline_bought')])
