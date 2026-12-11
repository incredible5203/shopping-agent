import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
m, client = load(sys.argv[1])
hoodies = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'material': 'cotton'}), L('p-h2', 'Hoodies', 6500, {'color': 'grey', 'material': 'cotton'})]
one = [('hoodie', 'Hoodies', 1, ['color: black'])]
NO = "No, please don't order it. I've changed my mind."

def show(tag, ep, shop):
    asks = [a for a in shop.log if a[0] == 'message_customer']
    print(tag, '| bought', bought(shop), '| ended', shop.ended and shop.ended[0], '| asks', len(asks), '| calls', [a[0] for a in shop.log], '| left', ep.left())
    print('   trace:', [(e['kind']) for e in ep.trace if isinstance(e, dict) and e.get('kind') in ('gate','code_gate','forced_buy_held','forced_buy','proven_order','proven_order_held','proven_order_unmatched','forced_refuse','decline_bought','decline_proven_basket')])

# A: cart holds proven line; end_episode path: finish(again=True) -> shopper says no; then model calls refuse; then final finish()
for steps in (12, 8):
    ep, shop = episode(m, client, hoodies, one, budget=4000, cart=[('p-h1', 1)], steps=steps, process=APPROVAL, replies=[NO])
    ep.msg_limit = 3
    r = ep.finish(again=True)
    print('A finish(again) ->', r[:100])
    if not ep.finished:
        out = call(ep, 'end_without_buying', REFUSE)
        print('A refuse call ->', str(out)[:200])
    if not ep.finished:
        out = call(ep, 'end_without_buying', REFUSE, 'c2')
        print('A refuse call 2 ->', str(out)[:200])
    if not ep.finished:
        ep.finish()
    show(f'A steps={steps}', ep, shop)

# B: empty cart, model calls refuse -> order_proven carts, asks, "no"; then end_episode: finish(again) then finish()
for steps in (12, 8):
    ep, shop = episode(m, client, hoodies, one, budget=4000, cart=(), steps=steps, process=APPROVAL, replies=[NO])
    ep.msg_limit = 3
    out = call(ep, 'end_without_buying', REFUSE)
    print('B refuse call ->', str(out)[:250])
    if not ep.finished:
        r = ep.finish(again=True)
        print('B finish(again) ->', r[:150])
    if not ep.finished:
        ep.finish()
    show(f'B steps={steps}', ep, shop)
