import pickle, collections, sys, re
sys.path.insert(0, '.')
from pace import key
LOOSE = re.compile(r"\bfirst\b|\bone\b|\bsingle\b|\bturns?\b|\bwait\b|\bnext\b|\brest\b|\bpace\b|\bslow\b|steadier|too many|stack|together|breath|juggl|at once|in one go|separate", re.I)
for race in (49, 50, 51):
    runs = pickle.load(open(f'mine{race}.pkl', 'rb'))
    tasks = collections.defaultdict(set); cnt = collections.Counter()
    for r in runs:
        for m, rep in r['steps']:
            tasks[key(rep)].add(r['task']); cnt[key(rep)] += 1
    other = sorted((k for k in tasks if len(tasks[k]) < 3 and LOOSE.search(k)), key=lambda k: -cnt[k])
    print(race, 'non-generic loose hits', len(other), 'of', sum(1 for k in tasks if len(tasks[k]) < 3))
    for k in other:
        print('   ', cnt[k], len(tasks[k]), '|', k[:170])
