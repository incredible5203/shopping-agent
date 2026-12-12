import pickle, collections, sys, re
sys.path.insert(0, '.')
from pace import key
from pacelabels import pacing_set, shapes
from width import width
race = int(sys.argv[1]); show = len(sys.argv) > 2
runs = pickle.load(open(f'mine{race}.pkl', 'rb'))
P = pacing_set(race, runs); S = shapes(runs)
tally = collections.Counter(); flagged = []
for r in runs:
    st = r['steps']
    for i in range(1, len(st)):
        if key(st[i-1][1]) in P:
            m = st[i][0]
            w, ns, fl = width(m)
            sev = S[r['task']] > 1
            tally[(sev, 'w=0' if w == 0 else 'w=1' if w == 1 else 'w>=2')] += 1
            if w != 1 or fl or re.search(r",| or | and |/", m):
                flagged.append((sev, r['agent'], w, fl, m))
print(race, sorted(tally.items()))
if show:
    for x in flagged:
        print('  ', x[0], x[1], x[2], x[3], '|', x[4][:230])
