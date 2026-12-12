"""Reply classes of messages sent after the first cart mutation, by race, task shape and wording; and the same
for train. Task shape: distinct product ids carted in passing runs (median), else in all runs."""
import collections, pickle, re, statistics, sys, json
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/holdon-verify/scripts')
from roles import ROLE, HOLD_REPLY
from templates import CONFUSED, PACING, ACK
eps = pickle.load(open(sys.argv[1], 'rb'))
H = re.compile(HOLD_REPLY, re.I)
ID = re.compile(r'p-[0-9a-f]{12}')
APPROVAL = re.compile(r"\b(?:place (?:the|your|this) order|placing (?:the|your) order|go ahead|proceed|check ?out|confirm|approv\w*|purchase|shall i (?:buy|order|place)|ok(?:ay)? to (?:buy|order)|(?:the|order|basket|cart) total|total (?:is|comes|of))\b", re.I)
# task shape
ids_by_run = collections.defaultdict(list)
for e in eps:
    ids = set()
    for s in e['steps']:
        if ROLE.get((e['race'], s['tool'])) == 'cart':
            ids |= set(ID.findall(json.dumps(s['args'])))
    ids_by_run[(e['race'], e['task'])].append((e['passed'], len(ids)))
shape = {}
for k, runs in ids_by_run.items():
    p = [n for ok, n in runs if ok]
    use = p if p else [n for ok, n in runs if n > 0] or [0]
    shape[k] = 'multi' if statistics.median(use) >= 2 else 'one'
# confused replies by shape (sanity: confused should be ~ multi only)
def cls(race, r):
    if r in CONFUSED[race]: return 'confused'
    if r in PACING[race]: return 'pacing'
    if r in ACK[race]: return 'ack'
    return 'other'
c = collections.Counter()
for e in eps:
    carted = False
    sh = shape[(e['race'], e['task'])]
    for s in e['steps']:
        role = ROLE.get((e['race'], s['tool']))
        if role == 'message' and s['reply'] is not None:
            k = cls(e['race'], s['reply'])
            pos = 'after' if carted else 'before'
            ap = 'approval' if APPROVAL.search(str(s['msg'] or '')) else 'other'
            c[(e['race'], pos, sh, ap, k)] += 1
            c[(e['race'], pos, sh, ap, 'ALL')] += 1
        if role == 'cart':
            carted = True
print('task shapes', collections.Counter((k[0], v) for k, v in shape.items()))
for race in ('49', '50', '51'):
    for pos in ('before', 'after'):
        for sh in ('one', 'multi'):
            for ap in ('approval', 'other'):
                tot = c[(race, pos, sh, ap, 'ALL')]
                if not tot: continue
                print(race, pos, sh, ap, 'n', tot, ' '.join(f'{k}={c[(race, pos, sh, ap, k)]}' for k in ('confused', 'pacing', 'ack', 'other')),
                      'confused share', round(c[(race, pos, sh, ap, 'confused')] / tot, 3))
