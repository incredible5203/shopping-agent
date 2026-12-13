"""Race 52 per-task verdicts of train (v13) and sasu_v8 from problems.json (raw2), no feedback bodies needed."""
import json, gzip, collections, sys
R = '/work/_tensor/oro/harvest/race52-2026-12-13/raw2/'
sel = json.load(open(R + 'race-selection.json'))['agents']
res = {}
for a in sel:
    if a['agent_name'] not in ('train', 'sasu_v8'):
        continue
    doc = json.load(gzip.open(f"{R}race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
    runs = doc.get('generated_results') or doc.get('validator_results') or []
    d = collections.defaultdict(list)
    print(a['agent_name'], 'runs', len(runs), [ (g['identity'].get('score'), g['identity'].get('validator_hotkey','')[:6]) for g in runs])
    for g in runs:
        for it in g['items']['items']:
            d[it['item_id']].append(it['verdict_status'])
    res[a['agent_name']] = d
    print('  verdict counts', collections.Counter(v for vs in d.values() for v in vs))
t, s = res['train'], res['sasu_v8']
tasks = sorted(set(t) | set(s))
print('tasks', len(tasks))
def npass(vs): return sum(v in ('passed', 'pass', 'PASSED', 'success') for v in vs)
print('verdict vocab', set(v for d in res.values() for vs in d.values() for v in vs))
diff = [(x, t.get(x), s.get(x)) for x in tasks if t.get(x) != s.get(x)]
print('tasks with differing verdict lists', len(diff))
for x in diff: print('  ', x)
import random
dd = [npass(t[x]) - npass(s[x]) for x in tasks]
print('sum train-sasu passes', sum(dd), 'tasks train better', sum(d > 0 for d in dd), 'sasu better', sum(d < 0 for d in dd))
obs = sum(dd); random.seed(1); n = 20000
ge = sum(abs(sum(d if random.random() < .5 else -d for d in dd)) >= abs(obs) for _ in range(n))
print('paired sign-flip p (two-sided)', ge / n)
# run-to-run noise of each agent: disagreements between its own two runs
for nm, d in res.items():
    print(nm, 'tasks whose two runs disagree', sum(len(set(v)) > 1 for v in d.values()))
