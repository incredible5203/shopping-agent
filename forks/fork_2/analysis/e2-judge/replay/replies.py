"""Shopper replies of one race, with the tasks each appears in (generic = five or more tasks), into replies<RACE>.pkl.
Usage (in the working directory): python3 -I replies.py RACE"""
import collections, pickle, sys
race = int(sys.argv[1])
eps = pickle.load(open(f'eps{race}.pkl', 'rb'))
rep = collections.Counter(); rtask = collections.defaultdict(set)
for e in eps:
    b = e['body']
    if not b:
        continue
    for s in b['interaction']:
        r = s.get('shopper_message')
        if r:
            rep[r] += 1; rtask[r].add(b['task_id'])
generic = {r for r in rep if len(rtask[r]) >= 5}
pickle.dump((rep, {k: sorted(v) for k, v in rtask.items()}, generic), open(f'replies{race}.pkl', 'wb'))
print(race, 'distinct', len(rep), 'generic', len(generic))
