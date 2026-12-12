"""Replicate the finding's counts with the reviewer's ASK definition (copied regex text), on my own loader."""
import collections, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G1-approval/scripts')
from common2 import *
ASK = re.compile(r"\b(shall i|should i|may i|can i|ok(ay)? (to|if i)|do you want me to|would you like me to|are you happy for me to|"
                 r"is it ok|good to go|ready (for me )?to)\b[^?]{0,80}\b(order|check ?out|place|purchase|buy|go ahead|proceed|finali[sz]e)\b|"
                 r"\b(approve|approval|confirm)\b[^?]{0,60}\b(order|basket|cart|purchase|pick|choice|selection)\b|"
                 r"\b(before i (order|buy|place|check ?out|purchase))\b", re.I)
eps = load()
runs = collections.Counter(); msgs = collections.Counter(); nrun = collections.Counter(); replies = collections.Counter()
after = collections.Counter(); msgs_after_cart_runs = collections.Counter(); msgs_after_cart = collections.Counter()
pairs = []
for e in eps:
    g = group(e); r = e['race']; nrun[(r, g)] += 1
    hit = False; first_cart = None; any_after = False
    for k, s in enumerate(e['steps']):
        ro = role(s['tool'])
        if ro == 'cart' and first_cart is None:
            first_cart = k
        if ro == 'msg':
            if s['reply'] is not None:
                replies[r] += 1
            if first_cart is not None:
                any_after = True; msgs_after_cart[(r, g)] += 1
            t = msg_text(s)
            if ASK.search(t):
                hit = True; msgs[(r, g)] += 1
                if first_cart is not None:
                    after[(r, g)] += 1
                pairs.append((r, g, e['agent'], e['task'], e['validator'][:8], e['cat'], first_cart is not None and k > first_cart, t, s['reply']))
    runs[(r, g)] += hit
    msgs_after_cart_runs[(r, g)] += any_after
for r in '49 50 51'.split():
    for g in ('field', 'sasu', 'train_v1', 'train_v2'):
        if nrun[(r, g)]:
            print(r, g, 'runs', nrun[(r, g)], 'runs_with_ask', runs[(r, g)], 'ask_msgs', msgs[(r, g)], 'ask_after_cart', after[(r, g)],
                  'runs_with_msg_after_first_cart', msgs_after_cart_runs[(r, g)], 'msgs_after_first_cart', msgs_after_cart[(r, g)])
    print(r, 'replies (non-null)', replies[r])
print('total ask msgs', len(pairs), 'total replies', sum(replies.values()))
import pickle
pickle.dump(pairs, open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G1-approval/out/ask_pairs.pkl', 'wb'))
