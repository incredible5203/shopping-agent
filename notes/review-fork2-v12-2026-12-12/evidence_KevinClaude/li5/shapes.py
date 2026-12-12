# Task shape (one item / several items) per the analysis's definition (task_shape.py: most common placed order size
# across the field > 1), using the repository's read-only loader field_divergence.load. Output: shapes.json
import sys, json, collections, pickle
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import field_divergence as FD
out = {}
for name, raw in (('r50', '/work/_tensor/oro/harvest/race50-2026-12-11/raw'), ('r51', '/work/_tensor/oro/harvest/race51-2026-12-12/raw')):
    runs = FD.load(raw)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    shape = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        shape[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
    out[name] = shape
    print(name, 'tasks', len(shape), collections.Counter(shape.values()), 'runs', len(runs))
    pickle.dump([{k: v for k, v in r.items() if k in ('agent', 'task', 'validator', 'passed', 'placed', 'order', 'pairs')} for r in runs], open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/li5/{name}_runs.pkl', 'wb'))
json.dump(out, open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/li5/shapes.json', 'w'))
