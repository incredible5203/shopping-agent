"""v8's HOLD_REPLY (agent_v8.py:165, copied as data) over every race 49-51 shopper reply; and over replies to
messages sent after the first cart mutation (order-stage proxy)."""
import collections, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v8defects/scripts')
from common import *  # noqa
HOLD_REPLY = "^\\s*(?:(?:no|nope|nah)\\b(?=\\s*(?:[.,!;:\\u2014-]|$|thanks?\\b|thank you\\b|way\\b))|wait\\b|hold on\\b|stop\\b)|\\b(?:don'?t|do not|please don'?t) (?:order|buy|check out|go ahead|proceed|place)\\b|\\bnot yet\\b|\\binstead\\b|\\bchange (?:it|that|the|my)\\b"
eps = load()
c = collections.Counter()
ex = collections.Counter()
for e in eps:
    carted = False
    for s in e['steps']:
        if ROLE.get(s['tool']) == 'cart':
            carted = True
        if ROLE.get(s['tool']) == 'message' and s['reply']:
            r = str(s['reply'])
            c[(e['race'], 'replies')] += 1
            c[(e['race'], 'replies_after_cart')] += carted
            if re.search(HOLD_REPLY, r, re.I):
                c[(e['race'], 'hold_match')] += 1
                c[(e['race'], 'hold_match_after_cart')] += carted
                ex[(e['race'], carted, r[:110])] += 1
        for n in s['notes']:
            c[(e['race'], 'notes')] += 1
            if re.search(HOLD_REPLY, n, re.I):
                c[(e['race'], 'notes_hold_match')] += 1
for k in sorted(c):
    print(k, c[k])
for k, n in ex.most_common(30):
    print(n, k)
