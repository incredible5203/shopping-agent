"""Pass counts of train and sasu_v8 by task shape (one item / several items), races 49-51, with each task's
max observed step count (a proxy for its step limit) and the share of runs that declined (no order placed).
Uses the repo's field_divergence.load (read-only import)."""
import collections, os, sys, statistics
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.dont_write_bytecode = True
import field_divergence as FD
for raw in sys.argv[1:]:
    runs = FD.load(raw)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    shape = {}
    maxs = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        shape[t] = sizes.most_common(1)[0][0] if sizes else 0
        maxs[t] = max((r['steps'] or 0) for r in g)
    print('==', raw.split('/')[-2])
    sh = collections.Counter('several' if n > 1 else 'one' for n in shape.values())
    print('  tasks by shape', dict(sh), ' items per several-item task', dict(collections.Counter(n for n in shape.values() if n > 1)))
    for s in ('one', 'several'):
        st = [maxs[t] for t in shape if ('several' if shape[t] > 1 else 'one') == s]
        print(f'  {s}-item tasks: max observed steps median {statistics.median(st)} range {min(st)}-{max(st)}')
    for name in ('train', 'sasu_v8'):
        mine = [r for r in runs if r['agent'] == name]
        if not mine:
            continue
        for val in sorted({r['validator'][:8] for r in mine}):
            pass
        row = {}
        for s in ('one', 'several'):
            g = [r for r in mine if ('several' if shape[r['task']] > 1 else 'one') == s]
            row[s] = (sum(r['passed'] for r in g), len(g), sum(1 for r in g if not r['placed']))
        print(f'  {name:8s} passed/runs (declined): one-item {row["one"][0]}/{row["one"][1]} ({row["one"][2]})  several-item {row["several"][0]}/{row["several"][1]} ({row["several"][2]})  steps median {statistics.median([r["steps"] or 0 for r in mine])}')
