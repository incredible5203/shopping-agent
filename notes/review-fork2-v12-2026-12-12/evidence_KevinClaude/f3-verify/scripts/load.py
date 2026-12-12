"""Load one race harvest with the plan's own loader (field_divergence.load, read-only public data) and pickle it."""
import pickle, sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/qualifying-replica')
import field_divergence as FD  # noqa: E402
raw, out = sys.argv[1], sys.argv[2]
runs = FD.load(raw)
for r in runs:
    r['order'] = sorted(r['order'])
    for k in ('seen', 'opened', 'carted'):
        r[k] = sorted(r[k])
pickle.dump(runs, open(out, 'wb'))
print(raw, len(runs))
