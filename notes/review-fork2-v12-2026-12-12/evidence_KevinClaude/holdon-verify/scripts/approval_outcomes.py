"""Runs whose last approval-worded after-cart message drew a confused reply: did they buy, and did they pass?
(Does a confused reply at the approval step leave the task winnable by buying?)"""
import collections, pickle, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/holdon-verify/scripts')
from roles import ROLE
from templates import CONFUSED, PACING, ACK
eps = pickle.load(open(sys.argv[1], 'rb'))
APPROVAL = re.compile(r"\b(?:place (?:the|your|this) order|placing (?:the|your) order|go ahead|proceed|check ?out|confirm|approv\w*|purchase|shall i (?:buy|order|place)|ok(?:ay)? to (?:buy|order)|(?:the|order|basket|cart) total|total (?:is|comes|of))\b", re.I)
c = collections.Counter(); ex = collections.defaultdict(list)
for e in eps:
    carted = False; last = None; msgs_after_last = 0
    for s in e['steps']:
        role = ROLE.get((e['race'], s['tool']))
        if role == 'message' and s['reply'] is not None:
            if carted and APPROVAL.search(str(s['msg'] or '')):
                r = s['reply']
                k = 'confused' if r in CONFUSED[e['race']] else 'pacing' if r in PACING[e['race']] else 'ack' if r in ACK[e['race']] else 'other'
                last = (k, s['msg'], r); msgs_after_last = 0
            elif last:
                msgs_after_last += 1
        if role == 'cart':
            carted = True
    if not last:
        continue
    key = (e['race'], last[0], 're-asked' if msgs_after_last else 'last-msg', e['term'], 'PASS' if e['passed'] else 'fail')
    c[key] += 1
    if last[0] == 'confused' and len(ex[(e['race'], e['passed'])]) < 3:
        ex[(e['race'], e['passed'])].append((e['agent'], e['task'], e['cat'], last[1][:120], last[2][:60]))
for k in sorted(c): print(k, c[k])
for k, v in ex.items():
    print(k)
    for x in v: print('   ', x)
