"""Recompute HOLD_REPLY matches over every race 49-51 shopper reply, split by position relative to the first cart
mutation and by agent (train / field); count per template."""
import collections, pickle, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/holdon-verify/scripts')
from roles import ROLE, TRAIN, HOLD_REPLY
eps = pickle.load(open(sys.argv[1], 'rb'))
H = re.compile(HOLD_REPLY, re.I)
c = collections.Counter(); tmpl = collections.Counter(); nonmsg_reply = collections.Counter()
for e in eps:
    carted = False
    is_train = e['agent'] == 'train'
    for s in e['steps']:
        role = ROLE.get((e['race'], s['tool']))
        if s['reply'] is not None and role != 'message':
            nonmsg_reply[(e['race'], role)] += 1
        if role == 'message' and s['reply'] is not None:
            r = str(s['reply'])
            c[(e['race'], 'replies')] += 1
            c[(e['race'], 'replies_after_cart')] += carted
            if is_train:
                c[(e['race'], 'train_replies')] += 1
                c[(e['race'], 'train_replies_after_cart')] += carted
            if H.search(r):
                c[(e['race'], 'hold')] += 1
                c[(e['race'], 'hold_after_cart')] += carted
                if is_train:
                    c[(e['race'], 'train_hold')] += 1
                    c[(e['race'], 'train_hold_after_cart')] += carted
                tmpl[(e['race'], r)] += 1
                if carted:
                    tmpl[(e['race'], 'AFTER CART: ' + r + ' | agent=' + e['agent'] + ' task=' + str(e['task']) + ' passed=' + str(e['passed']) + ' msg=' + str(s['msg'])[:200])] += 1
        if role == 'cart':
            carted = True
for k in sorted(c):
    print(k, c[k])
print('replies on non-message steps', dict(nonmsg_reply))
for k, n in sorted(tmpl.items(), key=lambda x: (x[0][0], -x[1])):
    print(n, k)
