import sys, pickle, collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import shopper_replies as S
runs = pickle.load(open(sys.argv[1], 'rb'))
tasks = collections.defaultdict(set); count = collections.Counter()
for r in runs:
    for _, rep in r['pairs']:
        k = S.key(rep); tasks[k].add(r['task']); count[k] += 1
gen = sorted(((count[k], len(v), k) for k, v in tasks.items() if len(v) >= 5), reverse=True)
for n, t, k in gen:
    print(f'{(S.generic_class(k) or "OTHER")[:7]:7s} {n:5d} {t:4d}  {k[:140]}')
