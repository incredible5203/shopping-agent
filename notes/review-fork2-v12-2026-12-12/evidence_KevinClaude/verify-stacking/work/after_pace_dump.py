import pickle, collections, sys
sys.path.insert(0, '.')
from pace import key
from pacelabels import pacing_set, shapes
race = int(sys.argv[1])
runs = pickle.load(open(f'mine{race}.pkl', 'rb'))
P = pacing_set(race, runs); S = shapes(runs)
forms = collections.defaultdict(collections.Counter)
for r in runs:
    st = r['steps']
    for i in range(1, len(st)):
        if key(st[i-1][1]) in P:
            forms[r['agent']][st[i][0][:160]] += 1
for a, c in forms.items():
    print('==', a, sum(c.values()))
    for m, n in c.most_common(6):
        print('    ', n, '|', m)
