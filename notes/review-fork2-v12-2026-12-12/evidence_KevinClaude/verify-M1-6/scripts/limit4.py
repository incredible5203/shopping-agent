import pickle, collections
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/cache'
eps = pickle.load(open(f'{C}/eps49.pkl', 'rb'))
fam = 'w-0e005e1ce82b'
n_by = collections.Counter()
fourth = collections.Counter()
fifth = 0
msg_wo_reply = collections.Counter()
for e in eps:
    rep = [m for m in e['msgs'] if m[2]]
    n_by[(e['family'], len(rep))] += 1
    if e['family'] == fam and len(rep) >= 4:
        fourth[rep[3][2][:90]] += 1
    # messages sent with no shopper reply (tool called but no shopper_message)
for k in sorted(n_by):
    print(k, n_by[k])
print('distinct 4th replies', len(fourth))
for t, n in fourth.most_common(12):
    print(n, repr(t))
# message-tool calls with no shopper reply (refused?)
MSGT = {'MessageUser', 'UserAsk', 'shopperSay'}
for e in eps:
    pass
import json, gzip, glob
raw = '/work/_tensor/oro/harvest/race49-2026-12-10/raw'
# look at observations of message tools beyond the limit in each family
seen = collections.Counter()
for e in eps[:2340]:
    cnt = 0
    for (si, text, shop, msg) in e['msgs']:
        cnt += 1
print('ok')
