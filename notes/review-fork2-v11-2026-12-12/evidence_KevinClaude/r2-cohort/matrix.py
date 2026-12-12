"""Pairwise first-message identity ('any' metric, % of 90 tasks) among all harvested agents per race."""
import pickle, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
E = pickle.load(open(os.path.join(HERE, 'eps.pkl'), 'rb'))
by = collections.defaultdict(lambda: collections.defaultdict(set))
for e in E:
    if e.get('m1'): by[(e['race'], e['agent'])][e['task']].add(e['m1'])
for rn in (49, 50):
    ags = sorted(a for (r, a) in by if r == rn)
    print('race', rn, '   ' + ' '.join(f'{a[:5]:>5s}' for a in ags))
    for a in ags:
        row = []
        for b in ags:
            A, B = by[(rn, a)], by[(rn, b)]
            if a == b:
                # self: run0 vs run1 identical -> tasks with exactly one distinct message
                row.append(sum(1 for t in A if len(A[t]) == 1))
            else:
                row.append(sum(1 for t in A if A[t] & B.get(t, set())))
        print(f'{a[:11]:11s} ' + ' '.join(f'{x:5d}' for x in row))
