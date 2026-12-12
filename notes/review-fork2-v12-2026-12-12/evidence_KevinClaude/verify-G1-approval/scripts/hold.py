"""v8's HOLD_REPLY (agent_v8.py:165, copied as text) on every shopper reply, by stage (after the first cart mutation) and group."""
import collections, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G1-approval/scripts')
from common2 import *
src = open('/work/_tensor/oro/private/oro/forks/fork_2/agent_v8.py').read()
line = [l for l in src.splitlines() if l.startswith('HOLD_REPLY = ')][0]
HOLD_REPLY = eval(line.split('=', 1)[1].strip())  # a plain string literal
src12 = open('/work/_tensor/oro/private/oro/forks/fork_2/agent_v12.py').read()
line12 = [l for l in src12.splitlines() if l.startswith('HOLD_REPLY = ')][0]
print('v8 == v12 HOLD_REPLY:', line == line12)
eps = load()
tot = collections.Counter(); hit = collections.Counter(); texts = collections.Counter(); who = collections.defaultdict(list)
for e in eps:
    r, g = e['race'], group(e)
    first_cart = None
    for k, s in enumerate(e['steps']):
        ro = role(s['tool'])
        if ro == 'cart' and first_cart is None:
            first_cart = k
        if ro != 'msg' or s['reply'] is None:
            continue
        st = 'after_cart' if first_cart is not None else 'before_cart'
        tot[(r, st)] += 1; tot[(r, g, st)] += 1
        if re.search(HOLD_REPLY, s['reply'], re.I):
            hit[(r, st)] += 1; hit[(r, g, st)] += 1
            texts[(r, st, s['reply'])] += 1
            who[(r, st, g)].append((e['agent'], e['task'], e['validator'][:8], e['cat'], msg_text(s)[:120], s['reply'][:100]))
for r in '49 50 51'.split():
    for st in ('before_cart', 'after_cart'):
        print(r, st, 'replies', tot[(r, st)], 'HOLD_REPLY matches', hit[(r, st)])
    for g in ('train_v1', 'train_v2', 'sasu'):
        for st in ('before_cart', 'after_cart'):
            if tot[(r, g, st)]:
                print('    ', g, st, tot[(r, g, st)], 'matches', hit[(r, g, st)])
print('\nDistinct matching reply texts:')
for k, v in sorted(texts.items(), key=lambda x: -x[1]):
    print(v, k)
print('\nAfter-cart matches:')
for k, v in who.items():
    if k[1] == 'after_cart':
        for x in v: print(k, x)
print('\ntrain/sasu matches (any stage):')
for k, v in who.items():
    if k[2] != 'field':
        for x in v: print(k, x)
