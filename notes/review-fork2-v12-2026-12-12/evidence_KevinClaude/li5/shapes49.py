import sys, json, collections, pickle
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import field_divergence as FD
runs = FD.load('/work/_tensor/oro/harvest/race49-2026-12-10/raw')
by = collections.defaultdict(list)
for r in runs:
    by[r['task']].append(r)
shape = {}
for t, g in by.items():
    sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
    shape[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
print('r49 tasks', len(shape), collections.Counter(shape.values()), 'runs', len(runs))
s = json.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/li5/shapes.json')); s['r49'] = shape
json.dump(s, open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/li5/shapes.json', 'w'))
pickle.dump([{k: v for k, v in r.items() if k in ('agent', 'task', 'validator', 'passed', 'placed', 'order', 'pairs')} for r in runs], open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/li5/r49_runs.pkl', 'wb'))
