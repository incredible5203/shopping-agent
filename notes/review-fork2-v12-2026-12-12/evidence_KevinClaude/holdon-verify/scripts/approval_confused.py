"""Confused replies to approval-worded after-cart messages: in which tasks, and whether the task's confused sub-pool
holds the Hold-on template; Hold-on draws there."""
import collections, pickle, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/holdon-verify/scripts')
from roles import ROLE, HOLD_REPLY
from templates import CONFUSED
eps = pickle.load(open(sys.argv[1], 'rb'))
H = re.compile(HOLD_REPLY, re.I)
APPROVAL = re.compile(r"\b(?:place (?:the|your|this) order|placing (?:the|your) order|go ahead|proceed|check ?out|confirm|approv\w*|purchase|shall i (?:buy|order|place)|ok(?:ay)? to (?:buy|order)|(?:the|order|basket|cart) total|total (?:is|comes|of))\b", re.I)
hold_tasks = collections.defaultdict(set)
for e in eps:
    for s in e['steps']:
        if ROLE.get((e['race'], s['tool'])) == 'message' and s['reply'] and H.search(s['reply']) and s['reply'] in CONFUSED[e['race']]:
            hold_tasks[e['race']].add(e['task'])
c = collections.Counter(); tasks = collections.defaultdict(collections.Counter)
for e in eps:
    carted = False
    for s in e['steps']:
        role = ROLE.get((e['race'], s['tool']))
        if role == 'message' and s['reply'] is not None and carted:
            ap = bool(APPROVAL.search(str(s['msg'] or '')))
            conf = s['reply'] in CONFUSED[e['race']]
            inpool = e['task'] in hold_tasks[e['race']]
            c[(e['race'], 'approval' if ap else 'other', 'confused' if conf else 'notconf', 'holdpool' if inpool else 'nopool')] += 1
            if conf and inpool:
                tasks[(e['race'], 'approval' if ap else 'other')][(e['task'], s['reply'][:60])] += 1
        if role == 'cart':
            carted = True
for k in sorted(c): print(k, c[k])
for k, v in tasks.items():
    print(k)
    for t, n in v.most_common(): print('   ', n, t)
