import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
m, client = load(sys.argv[1])
hoodies = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'material': 'cotton'}), L('p-h2', 'Hoodies', 6500, {'color': 'grey', 'material': 'cotton'})]
one = [('hoodie', 'Hoodies', 1, ['color: black'])]
# Shopper: first "wait, not yet", later "yes go ahead"
ep, shop = episode(m, client, hoodies, one, budget=4000, cart=[('p-h1', 1)], steps=14, process=APPROVAL,
                   replies=["Wait, not yet - let me check with my partner first.", "Yes, go ahead now."])
ep.msg_limit = 3
r = ep.order_proven('refuse call')
print('order_proven ->', r, '| gate_no', getattr(ep, 'gate_no', None), '| version', ep.version, '| asks', shop.nmsg)
for k in range(3):
    out = call(ep, 'checkout', {}, f'b{k}')
    print(f'model checkout #{k} ->', str(out)[:140].replace('\n', ' '), '| asks so far', shop.nmsg, '| finished', ep.finished)
if not ep.finished:
    ep.finish()
print('final: ended', shop.ended, '| asks', shop.nmsg, '| calls', [a[0] for a in shop.log])
