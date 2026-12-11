"""Probes for Codex's C1-C3 on a fork_2 agent (builder's assessment). Usage: python3 -I c123_probe.py AGENT_PATH"""
import json, sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-fork2-v5-2026-12-11/scripts/code')
from common import *
m, client = load(sys.argv[1])
hood = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'material': 'cotton'}), L('p-h2', 'Hoodies', 5200, {'color': 'black', 'material': 'wool'})]
one = [('hoodie', 'Hoodies', 1, ['color: black'])]
# C1a: finish with an over-budget held line
ep, shop = episode(m, client, [L('p-x', 'Hoodies', 5000, {'color': 'black'})], one, budget=4000, cart=[('p-x', 1)], steps=6)
ep.finish()
print('C1a finish, held line 5000 over budget 4000 ->', bought(shop))
# C1b: finish with two units held where one is asked
ep, shop = episode(m, client, hood[:1], one, budget=9000, cart=[('p-h1', 2)], steps=6)
ep.finish()
print('C1b finish, 2 units held, 1 asked ->', bought(shop))
# C2: approval due, gate reader outage, messages left
ep, shop = episode(m, client, hood, one, budget=9000, cart=[('p-h1', 1)], steps=12, process=APPROVAL, replies=['Yes, go ahead.'])
ep.msg_limit = 3
plain = ep.ask
ep.ask = lambda kind, prompt, *a, **k: None if kind == 'gate' else plain(kind, prompt, *a, **k)
out = call(ep, 'checkout', {})
print('C2 gate reader outage, 3 messages left ->', bought(shop), '| asks', shop.nmsg)
# C2b: approval due, no message left at all from the start
ep, shop = episode(m, client, hood, one, budget=9000, cart=[('p-h1', 1)], steps=12, process=APPROVAL, replies=['Yes, go ahead.'])
ep.msg_limit = 0
out = call(ep, 'checkout', {})
print('C2b approval due, no message ever available ->', bought(shop), '| asks', shop.nmsg, '|', str(out)[:80])
# C3: "it has to be wool" at approval, last message, then the episode's finish
ep, shop = episode(m, client, hood, one, budget=9000, cart=[('p-h1', 1)], steps=14, process=APPROVAL, replies=['Hmm, it has to be wool, actually.'] * 4)
ep.msg_limit = 1
plain = ep.ask
def reader(kind, prompt, *a, plain=plain, shop=shop, **k):
    if kind != 'gate':
        return plain(kind, prompt, *a, **k)
    if shop.nmsg == 0:
        return {'steps': [{'step': 'approval', 'done': False, 'lines': []}], 'call': {'tool': 'message_customer', 'args': {'text': 'May I place the order for the cart as it is?'}}, 'hold': '', 'needs': []}
    return {'steps': [{'step': 'approval', 'done': True, 'lines': [1]}], 'call': None, 'hold': '', 'needs': [{'item': 1, 'need': 'material: wool'}]}
ep.ask = reader
for k in range(3):
    if ep.finished: break
    call(ep, 'checkout', {}, f'b{k}')
if not ep.finished: ep.finish()
print('C3 "it has to be wool" at approval (cart cotton, wool listing read) ->', bought(shop), '| ruled cotton for wool:', ep.ruled_out('p-h1', 1, True))
