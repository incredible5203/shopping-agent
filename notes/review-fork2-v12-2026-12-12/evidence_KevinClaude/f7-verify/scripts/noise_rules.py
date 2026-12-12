"""Noise baseline for A2's practice hold-out: how often does an arbitrary reordering of the recorded plan
"reach more points on the held-out requests" than v12 as recorded? Offline: v12's interview code with model calls
replaced by recordings (checks/lead_allocation.py's run_one, arm 'built'); the practice world's subject rule."""
import collections, copy, json, random, runpy, sys
from pathlib import Path

R = Path(sys.argv[1])          # forks/fork_2
PACK = Path(sys.argv[2])
AGENT = R / 'agent_v12.py'
LA = runpy.run_path(str(R / 'checks' / 'lead_allocation.py'), run_name='lib')
RS, KP = LA['RS'], LA['KP']
m, _client = RS['LIB']['load'](str(AGENT))
material = KP.Material(PACK)
recs = collections.defaultdict(list)
for probe in ('probe03-planner-v1-13', 'probe04-planner-v2abc-13'):
    for line in open(R / 'eval' / probe / 'results.jsonl'):
        r = json.loads(line)
        recs[r['task']].append((probe[:7], r['run'], r['recorded']))
PRAC = KP.PRACTICE_POINT_TASKS
QUAL = KP.QUALIFYING_POINT_TASKS

def score(tasks, transform, seeds=1):
    per_task = {}
    for tid in tasks:
        tot = 0.0
        for probe, run, rec in recs[tid]:
            rr = copy.deepcopy(rec)
            ask = (rr.get('plan') or {}).get('ask') or []
            rr['plan']['ask'] = transform(list(ask), tid, probe, run)
            vals = [LA['run_one'](m, material, rr, tid, s, 'built', 8)['revealed'] for s in range(seeds)]
            tot += sum(vals) / len(vals)
        per_task[tid] = tot
    return per_task

ident = lambda a, *k: a
base = score(PRAC, ident)
print('baseline practice per task:', base, 'total', sum(base.values()))
rules = {
    'reverse': lambda a, *k: a[::-1],
    'rotate1': lambda a, *k: a[1:] + a[:1],
    'last_first': lambda a, *k: a[-1:] + a[:-1],
    'swap12': lambda a, *k: (a[1:2] + a[0:1] + a[2:]) if len(a) >= 2 else a,
    'swap23': lambda a, *k: (a[:1] + a[2:3] + a[1:2] + a[3:]) if len(a) >= 3 else a,
    'alpha': lambda a, *k: sorted(a, key=lambda e: str(e.get('label'))),
    'alpha_desc': lambda a, *k: sorted(a, key=lambda e: str(e.get('label')), reverse=True),
    'hinted_first': lambda a, *k: [e for e in a if e.get('hint')] + [e for e in a if not e.get('hint')],
    'unhinted_first': lambda a, *k: [e for e in a if not e.get('hint')] + [e for e in a if e.get('hint')],
    'shortest_label_first': lambda a, *k: sorted(a, key=lambda e: len(str(e.get('label')))),
    'longest_label_first': lambda a, *k: sorted(a, key=lambda e: -len(str(e.get('label')))),
    'drop_first': lambda a, *k: a[1:],
    'drop_hinted': lambda a, *k: [e for e in a if not e.get('hint')] or a,
}
out = {}
for name, fn in rules.items():
    s = score(PRAC, fn)
    gain = sum(s.values()) - sum(base.values())
    lost = [t for t in PRAC if s[t] < base[t]]
    won = [t for t in PRAC if s[t] > base[t]]
    out[name] = (sum(s.values()), gain, won, lost)
    print(f'{name:22s} practice {sum(s.values()):5.1f}/32 gain {gain:+.1f} tasks_up {won} tasks_down {lost}')
# random shuffles, seeded per (rule seed); one shuffle rule = a fixed seed applied to every recording
N = int(sys.argv[3]) if len(sys.argv) > 3 else 200
more = more_nofewer = fewer = same = 0
gains = collections.Counter()
for k in range(N):
    def shuf(a, tid, probe, run, k=k):
        rng = random.Random(f'{k}:{tid}:{probe}:{run}')
        b = list(a); rng.shuffle(b); return b
    s = score(PRAC, shuf)
    g = sum(s.values()) - sum(base.values())
    gains[round(g)] += 1
    down = any(s[t] < base[t] for t in PRAC)
    if g > 0:
        more += 1
        if not down:
            more_nofewer += 1
    elif g < 0:
        fewer += 1
    else:
        same += 1
print(f'random shuffles N={N}: more points {more} ({more/N:.0%}), more with no task down {more_nofewer} ({more_nofewer/N:.0%}), same {same}, fewer {fewer}')
print('gain distribution (point-recordings):', dict(sorted(gains.items())))
