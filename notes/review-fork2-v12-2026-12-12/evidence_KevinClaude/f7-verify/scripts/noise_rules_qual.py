import collections, copy, json, runpy, sys
from pathlib import Path
R = Path(sys.argv[1]); PACK = Path(sys.argv[2]); SEEDS = int(sys.argv[3])
LA = runpy.run_path(str(R / 'checks' / 'lead_allocation.py'), run_name='lib')
RS, KP = LA['RS'], LA['KP']
m, _c = RS['LIB']['load'](str(R / 'agent_v12.py'))
material = KP.Material(PACK)
recs = collections.defaultdict(list)
for probe in ('probe03-planner-v1-13', 'probe04-planner-v2abc-13'):
    for line in open(R / 'eval' / probe / 'results.jsonl'):
        r = json.loads(line); recs[r['task']].append((probe[:7], r['run'], r['recorded']))
def score(tasks, fn):
    out = {}
    for tid in tasks:
        tot = 0.0
        for probe, run, rec in recs[tid]:
            rr = copy.deepcopy(rec); rr['plan']['ask'] = fn(list(rr['plan'].get('ask') or []))
            vals = [LA['run_one'](m, material, rr, tid, s, 'built', 8)['revealed'] for s in range(SEEDS)]
            tot += sum(vals) / len(vals)
        out[tid] = tot
    return out
rules = {'identity': lambda a: a,
         'swap23': lambda a: (a[:1] + a[2:3] + a[1:2] + a[3:]) if len(a) >= 3 else a,
         'shortest_label_first': lambda a: sorted(a, key=lambda e: len(str(e.get('label'))))}
base = None
for name, fn in rules.items():
    s = score(KP.QUALIFYING_POINT_TASKS, fn)
    if base is None: base = s
    print(f"{name:22s} qualifying {sum(s.values()):5.2f}/32 per task {{{', '.join(f'{k}: {v:.2f}' for k, v in s.items())}}} down {[t for t in s if s[t] < base[t] - 1e-9]} up {[t for t in s if s[t] > base[t] + 1e-9]}")
