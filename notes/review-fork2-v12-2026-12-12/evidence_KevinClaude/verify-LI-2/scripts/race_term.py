# Termination codes and step counts per task: which runs stop at the task's field max, and with which code.
import gzip, json, pickle, collections
D = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-2/race_runs.pkl', 'rb'))
for race in ('r50', 'r51'):
    runs, fb = D[race]
    for r in runs:
        p = fb.get(r['ep'])
        if not p:
            continue
        b = json.load(gzip.open(p))['body']
        r['term'] = b.get('termination_code'); r['end'] = b.get('end_reason'); r['outcome'] = b.get('outcome')
        r['fail'] = b.get('failure_category')
    tasks = collections.defaultdict(list)
    for r in runs:
        tasks[r['task']].append(r)
    print('==', race, 'termination codes:', collections.Counter(r.get('term') for r in runs).most_common(12))
    print('   end reasons:', collections.Counter(r.get('end') for r in runs).most_common(8))
    at_max = collections.Counter()
    for t, g in tasks.items():
        m = max(r['steps'] or 0 for r in g)
        for r in g:
            if r['steps'] == m:
                at_max[(r.get('term'), r.get('end'))] += 1
    print('   codes of runs at their task field max:', at_max.most_common(10))
    lim = collections.Counter((r.get('term'), r['steps']) for r in runs if r.get('term') and ('step' in str(r.get('term')) or 'max' in str(r.get('term'))))
    print('   step-limit-like codes by steps:', sorted(lim.items())[:40])
pickle.dump(D, open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-2/race_runs.pkl', 'wb'))
