import sys, pickle, collections, re
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import shopper_replies as S
runs = pickle.load(open(sys.argv[1], 'rb'))
tasks = collections.defaultdict(set); count = collections.Counter()
for r in runs:
    for _, rep in r['pairs']:
        k = S.key(rep); tasks[k].add(r['task']); count[k] += 1
gen = {k for k, v in tasks.items() if len(v) >= 5}
cls = collections.Counter(); byc = collections.defaultdict(list)
for k in gen:
    c = S.generic_class(k) or 'generic other'
    cls[c] += count[k]; byc[c].append((count[k], len(tasks[k]), k))
print('generic texts', len(gen), 'by class (replies):', dict(cls))
for c in ('pacing', 'generic other'):
    print('==', c)
    for n, t, k in sorted(byc[c], reverse=True)[:int(sys.argv[2])]:
        print(f'  {n:5d} {t:4d}  {k[:150]}')
