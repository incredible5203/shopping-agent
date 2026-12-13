"""D4: run the frozen field_divergence.load read-only on race 52; order sizes of passing runs per world."""
import sys, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import field_divergence as F
runs = F.load(sys.argv[1])
fam = {}
import json, gzip, glob, os
c = collections.defaultdict(collections.Counter)
by = collections.defaultdict(list)
for r in runs:
    by[r['task']].append(r)
# world from task: read from our pickle
import pickle
mine = pickle.load(open('/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue-order-verify/r52.pkl', 'rb'))
world = {r['task']: r['world'][:6] for r in mine}
for r in runs:
    if r['passed']:
        c[world[r['task']]][len(r['order'])] += 1
for w in sorted(c):
    print(w, 'passing runs by parsed order size:', dict(sorted(c[w].items())))
# shapes as heard_by_shape would read them: most common order size of passing orders
shape = collections.Counter()
for t, g in by.items():
    sizes = collections.Counter(len(r['order']) for r in g if r['passed'] and r['placed'])
    shape[(world[t], 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one')] += 1
print(sorted(shape.items()))
