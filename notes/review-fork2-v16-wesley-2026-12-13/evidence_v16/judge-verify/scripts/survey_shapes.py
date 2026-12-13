import sys, pickle, json, collections
sys.dont_write_bytecode = True
runs = pickle.load(open(sys.argv[1], 'rb'))
tools = collections.Counter(); ex = {}
per_task = collections.Counter((r['agent'], r['task']) for r in runs)
print('runs per (agent,task):', collections.Counter(per_task.values()))
print('tasks', len({r['task'] for r in runs}), 'worlds', collections.Counter(r['world'][:8] for r in runs))
for r in runs:
    for s in r['steps']:
        for t, a, o in s['calls']:
            k = (r['world'][:8], t)
            tools[k] += 1
            if k not in ex:
                ex[k] = (json.dumps(a)[:200], json.dumps(o)[:400])
for k, n in sorted(tools.items()):
    print(k, n); print('   args', ex[k][0]); print('   obs ', ex[k][1])
