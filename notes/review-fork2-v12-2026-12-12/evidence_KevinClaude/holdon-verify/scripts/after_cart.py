"""Messages sent after the first cart mutation: train's in full; the field's approval-worded ones with replies."""
import collections, pickle, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/holdon-verify/scripts')
from roles import ROLE, HOLD_REPLY
eps = pickle.load(open(sys.argv[1], 'rb'))
H = re.compile(HOLD_REPLY, re.I)
APPROVAL = re.compile(r"\b(?:place (?:the|your|this) order|placing (?:the|your) order|go ahead|proceed|check ?out|confirm|approv\w*|purchase|shall i (?:buy|order|place)|ok(?:ay)? to (?:buy|order)|(?:the|order|basket|cart) total|total (?:is|comes|of))\b", re.I)
for e in eps:
    carted = False
    for s in e['steps']:
        role = ROLE.get((e['race'], s['tool']))
        if role == 'message' and carted and e['agent'] == 'train':
            print('TRAIN', e['race'], e['task'], e['passed'], s['i'], '|', str(s['msg'])[:200], '| R:', str(s['reply'])[:160])
        if role == 'cart':
            carted = True
print()
cnt = collections.Counter(); rep = collections.Counter()
for e in eps:
    carted = False
    for s in e['steps']:
        role = ROLE.get((e['race'], s['tool']))
        if role == 'message' and s['reply'] is not None:
            ap = bool(APPROVAL.search(str(s['msg'] or '')))
            cnt[(e['race'], 'after' if carted else 'before', 'approval' if ap else 'other')] += 1
            if ap and carted:
                rep[(e['race'], str(s['reply'])[:120])] += 1
        if role == 'cart':
            carted = True
for k in sorted(cnt):
    print(k, cnt[k])
print()
for k, n in sorted(rep.items(), key=lambda x: (x[0][0], -x[1]))[:400]:
    print(n, k)
