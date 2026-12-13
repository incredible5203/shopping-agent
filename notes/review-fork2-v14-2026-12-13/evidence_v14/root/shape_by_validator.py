import collections, sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools'); sys.dont_write_bytecode = True
import field_divergence as FD
raw = sys.argv[1]
runs = FD.load(raw)
by = collections.defaultdict(list)
for r in runs: by[r['task']].append(r)
shape = {}
for t, g in by.items():
    sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
    shape[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
vals = collections.defaultdict(set)
for r in runs:
    if r['agent'] in ('train', 'sasu_v8'): vals[r['agent']].add(r['validator'][:8])
common = vals['train'] & vals['sasu_v8']
print('validators train', sorted(vals['train']), 'sasu', sorted(vals['sasu_v8']), 'common', sorted(common))
for v in sorted(common):
    for name in ('train', 'sasu_v8'):
        g = [r for r in runs if r['agent'] == name and r['validator'].startswith(v)]
        o = [r for r in g if shape[r['task']] == 'one']; s = [r for r in g if shape[r['task']] == 'several']
        print(f'  {v} {name:8s} one-item {sum(r["passed"] for r in o)}/{len(o)}  several-item {sum(r["passed"] for r in s)}/{len(s)}')
