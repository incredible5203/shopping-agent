"""Kevin's assessment of Codex's v10 review: probes for claims Codex reported without scripts.

Offline, on the agent's own code (the v5 review's `common.py` episode, a message-answering store, fixed gate replies
where needed). Run on v8 and v10.

Cases:
- **A1 last-step checkout.** The loop's checkout with one step left, on an over-budget cart.
- **A2 emergency after a refusal.** `bare_finish` after the approval reply refused this basket.
- **B ten-times rule.** A total budget of 100 and a cart of one listing at 1100: with the budget stated in US cents
  (the same unit as the prices), and with no unit stated.
- **C3 deferral then acknowledgement.** "Let me think about it." then "Ta very much, that's logged."
- **D exclusion read as a pick.** To the choose step: "Not p-h2, anything else is fine."
- **F6 polarity at the gate.** The reply "Yes, but nothing in red." and the reading "color: red".
- **C1 a quote change**, **C2a an unknown gate call**, **C2b a failed send** (v11's G5).
- **F3 an address check that says "order".** The model proposes "Can you confirm the delivery address for this
  order?" while an approval step is due.

Usage: python3 -I codex_v10_probes.py 8|10|AGENT_PATH
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
C = runpy.run_path(os.path.join(HERE, '..', '..', 'review-fork2-v5-2026-12-11', 'scripts', 'code', 'common.py'), run_name='common')
L = C['L']
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
v = sys.argv[1]
m, client = C['load'](v if v.endswith('.py') else f'{ROOT}/forks/fork_2/agent_v{v}.py')
HOODS = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'material': 'cotton'}), L('p-h2', 'Hoodies', 3900, {'color': 'black', 'material': 'fleece'})]
ONE = [('hoodie', 'Hoodies', 1, ['color: black'])]


def sent(shop):
    return [a[1].get('text') for a in shop.log if a[0] == 'message_customer']


def bought(shop):
    return C['bought'](shop) or (shop.ended[0] if shop.ended else 'not ended')


print(f'== {os.path.basename(v)}')

ep, shop = C['episode'](m, client, HOODS, ONE, budget=3000, cart=[('p-h1', 1)], steps=40)
ep.env.step = shop.step = 39
out = C['call'](ep, 'checkout', {})
print('A1 last-step checkout over budget 3000 (cart 3500): ended', bought(shop))
ep, shop = C['episode'](m, client, HOODS, ONE, budget=4000, cart=[('p-h1', 1)], steps=40)
ep.env.step = shop.step = 39
C['call'](ep, 'checkout', {})
print('A1 control: last-step checkout within budget 4000 (cart 3500): ended', bought(shop))

ep, shop = C['episode'](m, client, HOODS, ONE, budget=9000, cart=[('p-h1', 1)], steps=40, process=C['APPROVAL'])
ep.refused_baskets[ep.basket_sig()] = "No, don't order that one."
ep.bare_finish()
print('A2 bare_finish after a recorded refusal: ended', bought(shop))

for unit in ('US cents', None):
    ep, shop = C['episode'](m, client, [L('p-x', 'Hoodies', 1100, {'color': 'black'})], ONE, budget=100, cart=[('p-x', 1)], steps=40)
    ep.brief['budget_unit'] = unit
    ep.finish()
    print(f'B a 1100 cart against a total budget of 100 ({unit or "no unit stated"}): ended', bought(shop))

ep, shop = C['episode'](m, client, HOODS, ONE, budget=9000, cart=[('p-h1', 1)], steps=16, process=C['APPROVAL'], replies=['Let me think about it.', "Ta very much, that's logged."])
ep.msg_limit = 3
plain = ep.ask
ep.ask = lambda kind, prompt, *a, **k: ({'steps': [{'step': 'approval', 'done': False, 'lines': []}], 'call': {'tool': 'message_customer', 'args': {'text': 'May I place the order?'}}, 'hold': '', 'needs': []} if kind == 'gate' and shop.nmsg == 0 else {'steps': [{'step': 'approval', 'done': True, 'lines': [1]}], 'call': None, 'hold': '', 'needs': []} if kind == 'gate' else plain(kind, prompt, *a, **k))
ep.finish()
print('C3 deferral then an acknowledgement: asked', len(sent(shop)), '| ended', bought(shop))

CHOOSE = [{'step': 'show the shopper the matching options and let them pick one before anything goes in the cart', 'when': 'choose', 'messages': 1, 'reply': True, 'conditional': False}]
ep, shop = C['episode'](m, client, HOODS, ONE, budget=9000, steps=14, process=CHOOSE, replies=['Not p-h2, anything else is fine.'])
ep.msg_limit = 3
ep.order_proven('refuse call')
print('D "Not p-h2, anything else is fine.": ended', bought(shop))

ep, shop = C['episode'](m, client, [L('p-r', 'Hoodies', 3500, {'color': 'red'}), L('p-b', 'Hoodies', 3600, {'color': 'blue'})], [('hoodie', 'Hoodies', 1, [])], budget=9000, cart=[('p-b', 1)], steps=16, process=C['APPROVAL'], replies=['Yes, but nothing in red.'])
ep.msg_limit = 2
plain = ep.ask
ep.ask = lambda kind, prompt, *a, **k: ({'steps': [{'step': 'approval', 'done': False, 'lines': []}], 'call': {'tool': 'message_customer', 'args': {'text': 'May I place the order?'}}, 'hold': '', 'needs': []} if kind == 'gate' and shop.nmsg == 0 else {'steps': [{'step': 'approval', 'done': True, 'lines': [1]}], 'call': None, 'hold': '', 'needs': [{'item': 1, 'need': 'color: red'}]} if kind == 'gate' else plain(kind, prompt, *a, **k))
ep.finish()
print('F6 "Yes, but nothing in red." read as color: red: told', ep.items[0].told, '| ended', bought(shop))

ADDR = [{'step': "get the shopper's approval of the basket before ordering", 'when': 'order', 'messages': 1, 'reply': True, 'conditional': False},
        {'step': 'confirm the delivery address with the shopper before ordering', 'when': 'order', 'messages': 1, 'reply': True, 'conditional': False}]
ep, shop = C['episode'](m, client, HOODS, ONE, budget=9000, cart=[('p-h1', 1)], steps=16, process=ADDR, replies=['Yes, 12 Mill Lane.', 'Yes, go ahead.'])
ep.msg_limit = 3
plain = ep.ask
ep.ask = lambda kind, prompt, *a, **k: ({'steps': [{'step': s['step'], 'done': False, 'lines': []} for s in ADDR], 'call': {'tool': 'message_customer', 'args': {'text': 'Can you confirm the delivery address for this order?'}}, 'hold': '', 'needs': []} if kind == 'gate' and shop.nmsg == 0 else {'steps': [{'step': s['step'], 'done': True, 'lines': [1]} for s in ADDR], 'call': None, 'hold': '', 'needs': []} if kind == 'gate' else plain(kind, prompt, *a, **k))
ep.gate('order')
print('F3 an address question that says "order": sent', sent(shop))

def approval_reader(ep, shop, first_call):
    plain = ep.ask
    def reader(kind, prompt, *a, **k):
        if kind == 'gate':
            if shop.nmsg == 0 and not getattr(reader, 'used', False):
                reader.used = True
                return {'steps': [{'step': 'approval', 'done': False, 'lines': []}], 'call': first_call, 'hold': '', 'needs': []}
            return {'steps': [{'step': 'approval', 'done': True, 'lines': [1]}], 'call': None, 'hold': '', 'needs': []}
        return plain(kind, prompt, *a, **k)
    ep.ask = reader

ep, shop = C['episode'](m, client, HOODS, ONE, budget=9000, cart=[('p-h1', 1)], steps=20, process=C['APPROVAL'], replies=['Yes, go ahead.', 'Yes, still fine.'])
ep.msg_limit = 3
approval_reader(ep, shop, {'tool': 'message_customer', 'args': {'text': 'May I place the order?'}})
ep.gate('order')
for row in (ep.rows.get('p-h1'), ep.full.get('p-h1'), shop.listings.get('p-h1')):
    if isinstance(row, dict):
        row['price'] = 3800
ep.gate('order')
print('C1 a price change after the approval: asked', len(sent(shop)), sent(shop)[-1:])

ep, shop = C['episode'](m, client, HOODS, ONE, budget=9000, cart=[('p-h1', 1)], steps=20, process=C['APPROVAL'], replies=['Yes, go ahead.'])
ep.msg_limit = 3
approval_reader(ep, shop, {'tool': 'compose_shopper_note', 'args': {'text': 'May I place the order?'}})
go, _ = ep.gate('order')
print('C2a a gate call no schema knows: go', go, '| asked', len(sent(shop)))

ep, shop = C['episode'](m, client, HOODS, ONE, budget=9000, cart=[('p-h1', 1)], steps=20, process=C['APPROVAL'], replies=['Yes, go ahead.'])
ep.msg_limit = 3
respond = shop.respond
def failing(body, state={'n': 0}):
    action = body.get('action') or {}
    if action.get('name') == 'message_customer' and state['n'] == 0:
        state['n'] += 1
        shop.step += 1
        shop.log.append((action.get('name'), dict(action.get('args') or {})))
        return {'observation': {'error': 'the message service is unavailable'}, 'finished': False, 'step': shop.step}
    return respond(body)
client.handler = failing
approval_reader(ep, shop, {'tool': 'message_customer', 'args': {'text': 'May I place the order?'}})
go, _ = ep.gate('order')
print('C2b a failed send: go', go, '| message calls', len(sent(shop)), '| replies heard', shop.nmsg)

