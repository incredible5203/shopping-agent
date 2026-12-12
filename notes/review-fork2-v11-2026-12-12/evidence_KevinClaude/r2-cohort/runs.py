"""Within-agent run-to-run structure: same outcome both runs (tasks), run0 vs run1 score, validator per run."""
import pickle, os, collections, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
E = pickle.load(open(os.path.join(HERE, 'eps.pkl'), 'rb'))
Y = collections.defaultdict(lambda: collections.defaultdict(lambda: [None, None])); V = collections.defaultdict(lambda: [set(), set()])
for e in E:
    Y[(e['race'], e['agent'])][e['task']][e['run']] = int(e['passed']); V[(e['race'], e['agent'])][e['run']].add(e['val'])
diffs = {49: [], 50: []}
for (rn, ag), T in sorted(Y.items()):
    same = sum(1 for t in T if T[t][0] == T[t][1]); r0 = sum(T[t][0] for t in T); r1 = sum(T[t][1] for t in T)
    both = sum(1 for t in T if T[t][0] and T[t][1]); one = sum(1 for t in T if T[t][0] != T[t][1])
    if ag != 'cruz': diffs[rn].append(r0 - r1)
    print(rn, f'{ag:12s} same-outcome {same}/90  run0 {r0} run1 {r1}  tasks passed both {both} exactly-one {one}  vals {[sorted(v) for v in V[(rn, ag)]]}')
for rn in diffs:
    d = diffs[rn]
    print(rn, 'run0-run1 diffs (excl cruz):', d, 'SD %.2f' % st.pstdev(d), 'RMS %.2f' % (sum(x * x for x in d) / len(d)) ** .5)
