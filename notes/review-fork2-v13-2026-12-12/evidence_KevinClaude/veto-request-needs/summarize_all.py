"""Across every distinct BRIEF reading of every fork_2 replica run: each reading weighted by its share of the task's
runs. Prints the run-share-weighted confusion (listings and real orders) and the per-task readings that differ.
Usage: python3 -I summarize_all.py replica_all_<mode>.jsonl"""
import sys
sys.dont_write_bytecode = True
import json, collections
rows = [json.loads(l) for l in open(sys.argv[1])]
runs_per_task = collections.defaultdict(set)
for r in rows:
    runs_per_task[r['task']] |= set(r['runs'])
def grp(r):
    if r['status'] != 'ok': return 'no detail'
    if not r['owners']: return 'not owned'
    if not r['ruled_hold']: return 'not ruled'
    c = r['clause'][str(r['ruled_hold'][0][1])][0]
    return 'key-absent' if c.startswith('KEY-ABSENT') else 'own-value' if c.startswith('OWN-VALUE') else 'other'
L = collections.defaultdict(lambda: collections.Counter()); W = collections.defaultdict(lambda: collections.Counter())
per = collections.defaultdict(lambda: collections.defaultdict(float))
for r in rows:
    share = len(r['runs']) / len(runs_per_task[r['task']])
    a = 'accepted' if r['category'] == 'correct' else 'rejected:' + r['category']
    g = grp(r)
    L[a][g] += share; W[a][g] += share * r['orders']
    per[(r['task'], r['listing'], r['category'], r['orders'])][g] += share
for name, T in (('listings (run-share weighted)', L), ('real orders (run-share weighted)', W)):
    print('==', name)
    for a in sorted(T):
        print('  %-30s' % a, ' | '.join('%s: %.1f' % (k, v) for k, v in sorted(T[a].items())))
print('== listings whose ruling depends on the reading (share ruled strictly between 0 and 1)')
for k, v in sorted(per.items()):
    ruled = sum(x for g, x in v.items() if g in ('key-absent', 'own-value', 'other'))
    if 0.001 < ruled < 0.999:
        print('  ', k, {g: round(x, 2) for g, x in v.items()})
print('== readings per task')
seen = collections.defaultdict(lambda: collections.defaultdict(set))
for r in rows:
    seen[r['task']][json.dumps(r['musts'])] |= set(r['runs'])
for t, v in sorted(seen.items()):
    print('  ', t, len(runs_per_task[t]), 'runs |', ' || '.join(f'{k} x{len(n)}' for k, n in sorted(v.items(), key=lambda z: -len(z[1]))))
