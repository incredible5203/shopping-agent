"""Kevin's assessment of Codex's v9 review: probes for the claims Codex reported without scripts.

Each case runs the agent's own code offline, with the gate and check models replaced by fixed replies where the case
needs them (the v5 review's `common.py` episode, a message-answering store). Run on v8 and v9.

Cases:
- **C-V2b repair after approval.** `finish` with an approval step: the cart holds 2 units where 1 is asked. Which
  basket did the approval question describe, and which basket was bought?
- **C-V2a no call.** The gate model reports the approval step undone and gives no call, with a message left.
- **R-B replies at the approval** (the agent_v10 plan): a deferral is re-asked once and held unless a yes follows;
  a confused reply is re-asked once when a message is left; an acknowledgement goes ahead.
- **C-V2c proof by an unrelated message.** A due approval step claimed with the line of an informational message sent
  after the cart changed.
- **C-V3a no check verdict.** The approval reply adds "it must be wool"; the only cart line states cotton; no other
  listing on the shelf states wool; the check model gives no verdict.
- **C-V3b gate reading without grounding.** The approval reply accepts the cotton cart; the gate model's reading says
  "material: wool". The shelf holds a wool listing.
- **C-V6i the quiet path.** "Anything but oak." to a material question.
- **C-V1a/b the basket check.** One unit carted where two are asked; an extra line no item owns.

Usage: python3 -I codex_probes.py 8|9|AGENT_PATH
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


def sent_texts(shop):
    return [a[1].get('text') for a in shop.log if a[0] == 'message_customer']


def gate_reader(ep, shop, needs_after=(), hold=''):
    plain = ep.ask

    def reader(kind, prompt, *a, **k):
        if kind == 'gate':
            if shop.nmsg == 0:
                return {'steps': [{'step': 'approval', 'done': False, 'lines': []}], 'call': {'tool': 'message_customer', 'args': {'text': 'May I place the order?'}}, 'hold': '', 'needs': []}
            return {'steps': [{'step': 'approval', 'done': True, 'lines': [1]}], 'call': None, 'hold': hold, 'needs': list(needs_after)}
        return plain(kind, prompt, *a, **k)
    ep.ask = reader


print(f'== v{v}')

hoods = [L('p-h1', 'Hoodies', 3500, {'color': 'black'})]
ep, shop = C['episode'](m, client, hoods, [('hoodie', 'Hoodies', 1, ['color: black'])], budget=9000, cart=[('p-h1', 2)], steps=14, process=C['APPROVAL'], replies=['Yes, go ahead.'])
ep.msg_limit = 2
gate_reader(ep, shop)
ep.finish()
print('C-V2b repair after approval: asked', sent_texts(shop), '| bought', C['bought'](shop), '| messages left', ep.msg_limit - ep.msg_used)

ep, shop = C['episode'](m, client, hoods, [('hoodie', 'Hoodies', 1, ['color: black'])], budget=9000, steps=14, process=C['APPROVAL'])
ep.done_log = ["step 8: message to the shopper 'For your information, the hoodie is made by Brandon.' -> reply 'Thanks.' (cart then: p-h1x1)"]
ep.done_steps = [8]
ep.cart_at = 6
steps = [{'step': C['APPROVAL'][0]['step'], 'when': 'order', 'messages': 1}]
got = ep.unproven_steps({'steps': [{'step': C['APPROVAL'][0]['step'], 'done': True, 'lines': [1]}]}, 'order', steps)
print('C-V2c proof by an unrelated message: unproven', len(got), '(0 = the informational message proves the approval)')

cards = [L('p-k1', 'Cardigans', 2000, {'material': 'cotton', 'color': 'grey'}), L('p-k2', 'Cardigans', 2600, {'color': 'blue'})]
ep, shop = C['episode'](m, client, cards, [('cardigan', 'Cardigans', 1, [])], budget=5000, cart=[('p-k1', 1)], steps=14, process=C['APPROVAL'], replies=['Yes, but it must be wool.'])
ep.msg_limit = 2
gate_reader(ep, shop, needs_after=[{'item': 1, 'need': 'material: wool'}])
ep.check_cart = lambda *a, **k: ''
ep.finish()
print('C-V3a no check verdict (only cotton stated): bought', C['bought'](shop) or (shop.ended[0] if shop.ended else None), '| musts', ep.items[0].musts, 'told', ep.items[0].told)

cards = [L('p-k1', 'Cardigans', 2000, {'material': 'cotton', 'color': 'grey'}), L('p-k3', 'Cardigans', 4800, {'material': 'wool', 'color': 'grey'})]
ep, shop = C['episode'](m, client, cards, [('cardigan', 'Cardigans', 1, [])], budget=5000, cart=[('p-k1', 1)], steps=14, process=C['APPROVAL'], replies=['Yes, the cotton one is fine, go ahead.'])
ep.msg_limit = 2
gate_reader(ep, shop, needs_after=[{'item': 1, 'need': 'material: wool'}])
ep.finish()
print('C-V3b gate reading not grounded (reply accepts cotton): bought', C['bought'](shop) or (shop.ended[0] if shop.ended else None), '| told', ep.items[0].told)

ep, shop = C['episode'](m, client, hoods, [('hoodie', 'Hoodies', 1, ['color: black'])], budget=9000, cart=[('p-h1', 1)], steps=14, process=C['APPROVAL'], replies=['Ta very much, that is logged.'])
ep.msg_limit = 2
plain = ep.ask
ep.ask = lambda kind, prompt, *a, **k: ({'steps': [{'step': C['APPROVAL'][0]['step'], 'done': False, 'lines': []}], 'call': None, 'hold': '', 'needs': []} if kind == 'gate' else plain(kind, prompt, *a, **k))
ep.finish()
print('C-V2a the gate model reports the approval undone and gives no call: asked', sent_texts(shop), '| bought', C['bought'](shop))

for replies, limit in ((['Let me think about it.', 'Yes, go ahead.'], 3), (['Let me think about it.', 'Let me think about it.'], 3),
                       (['Sorry, that went in one ear, can you give it to me in plain English?', 'Yes.'], 3),
                       (['Sorry, that went in one ear, can you give it to me in plain English?'], 1), (["Ta very much, that's logged."], 3)):
    ep, shop = C['episode'](m, client, hoods, [('hoodie', 'Hoodies', 1, ['color: black'])], budget=9000, cart=[('p-h1', 1)], steps=16, process=C['APPROVAL'], replies=replies)
    ep.msg_limit = limit
    gate_reader(ep, shop)
    ep.finish()
    print(f'R-B replies {replies} with {limit} message(s): asked {len(sent_texts(shop))} | bought', C['bought'](shop))

desks = [L('p-d1', 'Desks', 9000, {'width': '120 cm', 'material': 'oak'}), L('p-d2', 'Desks', 7000, {'width': '120 cm', 'material': 'bamboo'})]
ep, shop = C['episode'](m, client, desks, [('desk', 'Desks', 1, [])], budget=20000)
ep.hear_reads = 1
q = [(1, 'What material would you like for the desk?', 'Anything but oak.')]
print('C-V6i quiet path on "Anything but oak.": skipped the reader =', ep.quiet_reply(q))

if hasattr(ep, 'basket_faults'):
    ep, shop = C['episode'](m, client, hoods + [L('p-x1', 'Mugs', 500, {'color': 'red'})], [('hoodie', 'Hoodies', 2, ['color: black'])], budget=9000)
    print('C-V1a one unit where two are asked: faults', ep.basket_faults({'p-h1': 1}))
    print('C-V1b an extra line no item owns: faults', ep.basket_faults({'p-h1': 2, 'p-x1': 1}))
else:
    print('C-V1a/b: no basket_faults in this version')
