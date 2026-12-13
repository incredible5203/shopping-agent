"""Non-property messages: when they were sent relative to the first cart write and the final order/decline call."""
import sys, pickle, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue')
import load52
runs = load52.load('/work/_tensor/oro/harvest/race52-2026-12-13/raw2')
CART = {'hold_item', 'HoldToBasket', 'stash_to_basket'}
END = {'order_item', 'TaskWrapUp', 'order_end', 'pass_request'}
MSG = {'ask_shopper', 'BuyerSay', 'message'}
import re
QRE = re.compile(r'(?:what|which) (.+?) (?:would you like|should|do you)', re.I)
for r in runs:
    if r['agent'] not in ('train', 'sasu_v8', 'Curlew2'):
        continue
    first_cart = next((i for i, s in enumerate(r['steps']) if any(c['tool'] in CART for c in s['calls'])), None)
    end = next((i for i, s in enumerate(r['steps']) if any(c['tool'] in END for c in s['calls'])), None)
    msgs = [(i, ' '.join(str(v) for c in s['calls'] if c['tool'] in MSG for v in c['args'].values() if isinstance(v, str))) for i, s in enumerate(r['steps']) if any(c['tool'] in MSG for c in s['calls'])]
    for k, (i, t) in enumerate(msgs):
        if QRE.search(t.split('?')[0]):
            continue
        when = 'before any cart write' if first_cart is None or i < first_cart else 'after a cart write'
        print(f"{r['agent']:8s} {r['world'][:6]} {r['task']} {r['validator'][:6]} {'P' if r['passed'] else '.'} msg {k + 1}/{len(msgs)} at step {i} cart@{first_cart} end@{end} {when}: {t[:90]}")
