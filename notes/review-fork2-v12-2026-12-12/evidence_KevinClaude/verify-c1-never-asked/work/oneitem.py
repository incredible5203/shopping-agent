"""Race 51 (and 50): never-asked failures in one-item tasks for train and sasu_v8 - what the runs asked, to see whether
P-D (agent-side len(items) > 1) could have acted there."""
import collections, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-never-asked/work')
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-never-asked/work'
st = pickle.load(open(f'{W}/stages.pkl', 'rb'))
for race in (51, 50):
    d = pickle.load(open(f'{W}/r{race}.pkl', 'rb'))
    by_task = collections.defaultdict(list)
    for r in d['runs']:
        by_task[r['task']].append(r)
    rows = st[(race, 'all')]
    print(f'== race {race}')
    for (w, t, v, p), s in sorted(rows.items()):
        if s and s == ('dialogue', 'never') and d['shape'][t] == 'one':
            run = [r for r in by_task[t] if r['agent'] == w and r['validator'][:8] == v][0]
            sizes = collections.Counter(len(r['order']) for r in by_task[t] if r['placed'] and r['order'])
            passers = [x for x in by_task[t] if x['passed']]
            usual = {q for q in d['held'][t] if 2 * sum(q in x['heard'] for x in passers) > len(passers)}
            print(f'  {w:8s} {t} {v} order sizes {dict(sizes)} held {sorted(d["held"][t])} usual {sorted(usual)} heard {sorted(run["heard"])} order {len(run["order"])} placed {run["placed"]}')
            for m, rep, f in zip(run['msgs'], run['reply_texts'], run['asked_forms']):
                print(f'      Q[{",".join(sorted(f))}]: {m[:150]!r}')
                print(f'      A: {rep[:150]!r}')
