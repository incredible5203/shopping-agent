"""Estimated race exposure of v14's light-model plan route (heavy_plan_fits) on races 49-51 task shapes.
Inputs: items per task (mode of placed order sizes) and the max observed step count per task (a lower bound on the
step limit) from the public harvests; plan prompt chars ~ 5226 + 1796*(items-1) (out/plan_sizes.out medians); cost
before the plan $0.0017; steps used before the plan: 5 (assumed). INFERRED, not measured."""
import collections, sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools'); sys.dont_write_bytecode = True
import field_divergence as FD
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/checks')
import finish as F
A, _ = F.load('/work/_tensor/oro/private/oro/forks/fork_2/agent.py')
H = A.HEAVY
def heavy_ok(items, left, used=5):
    chars = 5226 + 1796 * (items - 1)
    guess = (chars * A.IN_PRIOR[H] + A.OUT_PRIOR[H]) * A.GUESS_MARGIN
    return 0.0017 + guess + max(0, left - used) * A.STEP_ROOM <= A.SPEND_CEILING
for raw in sys.argv[1:]:
    runs = FD.load(raw)
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    c = collections.Counter()
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        n = sizes.most_common(1)[0][0] if sizes else 1
        L = max((r['steps'] or 0) for r in g)
        key = 'one-item' if n < 2 else f'{n}-item'
        c[(key, 'heavy' if heavy_ok(n, L) else 'LIGHT')] += 1
    print('==', raw.split('/')[-2], dict(sorted(c.items())))
