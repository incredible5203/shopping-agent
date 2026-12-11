"""Throwaway: code_gate hold reply at the choose stage; does the gate re-fire on every cart attempt?"""
import runpy, sys
LIB = runpy.run_path(sys.argv[2], run_name='lib')
m, client = LIB['load'](sys.argv[1])
COLA = [LIB['listing']('p-q00001', 'Cola', 59, {'pack type': 'single', 'packaging type': 'cans'})]
ep, store = LIB['episode'](m, client, listings=COLA, items=[('cola', 'Cola', 1, ['pack type: single'])], budget=5000)
inner = store.respond
def respond(body):
    a = body.get('action') or {}
    if a.get('name') == 'message_customer':
        store.step += 1; store.calls.append(('message_customer', (a.get('args') or {}).get('text')))
        return {'observation': {'reply': "No, I'd rather have the diet one instead."}, 'finished': False, 'step': store.step}
    return inner(body)
client.handler = respond
ep.msg_limit = 3
proc = {'step': 'Ask the shopper which brand they prefer before choosing an item', 'when': 'choose', 'messages': 1, 'reply': True}
ep.process = []
ep.read_process({'process': [proc]})
for p in ep.process:
    p['messages'], p['reply'] = 1, True
ep.process.append({'step': 'Ask the shopper to confirm the basket and wait for their yes before you check out', 'when': 'order', 'messages': 1, 'reply': True, 'conditional': False})
ep.keep_messages()
print('reserve', ep.reserve, 'msg_limit', ep.msg_limit)
for attempt in range(4):
    ok = ep.set_cart({'p-q00001': 1}, 0)
    print('attempt', attempt, 'set_cart ->', ok, '| msg_used', ep.msg_used, '| gate_due(choose)', ep.gate_due('choose'))
print([c for c in store.calls if isinstance(c, tuple)])
