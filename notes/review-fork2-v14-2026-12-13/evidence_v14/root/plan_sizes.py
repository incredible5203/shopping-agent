"""Plan-call prompt sizes and models in recorded smoke runs; the heavy-plan test of v14 (heavy_plan_fits) re-evaluated
for race step limits. guess = (chars * IN_PRIOR[HEAVY] + OUT_PRIOR[HEAVY]) * GUESS_MARGIN (heavy not yet observed)."""
import json, glob, sys, collections, statistics
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/checks'); sys.dont_write_bytecode = True
import finish as F
A, _ = F.load('/work/_tensor/oro/private/oro/forks/fork_2/agent.py')
PLAN_HEAD = A.PLAN[:60]
base = '/work/_tensor/oro/private/oro/forks/fork_2/eval/'
sizes = collections.defaultdict(list)
for r in sys.argv[1:]:
    for l in open(base + r + '/calls.jsonl'):
        c = json.loads(l)
        msgs = (c.get('request') or {}).get('messages') or []
        text = ''.join(m.get('content') if isinstance(m.get('content'), str) else json.dumps(m.get('content')) for m in msgs)
        if PLAN_HEAD in text:
            items = c['episode'].count('+') + 1
            sizes[items].append((A._chars(msgs), c['model'].split('/')[-1], round(c.get('cost') or 0, 4)))
for k, v in sorted(sizes.items()):
    ch = [x[0] for x in v]
    print(f'items {k}: plan calls {len(v)}, prompt chars median {statistics.median(ch)} range {min(ch)}-{max(ch)}, models {dict(collections.Counter(x[1] for x in v))}, cost median {statistics.median(x[2] for x in v)}')
H = A.HEAVY
def guess(chars): return (chars * A.IN_PRIOR.get(H, A.HEAVY_CHAR) + A.OUT_PRIOR.get(H, A.OUT_PRIOR_OTHER)) * A.GUESS_MARGIN
print('SPEND_CEILING', round(A.SPEND_CEILING, 5), 'STEP_ROOM', A.STEP_ROOM)
for chars in (5000, 7000, 9000, 10500, 12000):
    for cost in (0.0017,):
        room = A.SPEND_CEILING - cost - guess(chars)
        print(f'  plan prompt {chars} chars: heavy plan kept only while steps left <= {room / A.STEP_ROOM:.0f}')
