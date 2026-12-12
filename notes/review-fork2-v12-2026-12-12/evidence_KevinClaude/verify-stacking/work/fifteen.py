import pickle, collections, statistics, sys
sys.path.insert(0, '.')
from seg import parse
from firstq import prep
from width import width
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/'
race = 49
runs, S, by, reqtask = prep(race)
theirs = pickle.load(open(f'{W}race{race}.pkl', 'rb'))
per = collections.defaultdict(list)
for r in runs:
    msgs = [a for a in (parse(m) for m, rep in r['steps']) if a]
    per[r['task']].append(len({i for a in msgs for i, _ in a}))
seg_sev = {t for t, v in per.items() if statistics.median(v) >= 2}
comp = [t for t in by if S[t] > 1 and t not in seg_sev]
for t in comp:
    g = by[t]
    A = [r for r in g if r['agent'] != 'cruz' and r['fw'] >= 2]; B = [r for r in g if r['agent'] != 'cruz' and r['fw'] == 1]
    maxmsg = max(len(r['steps']) for r in g)
    print(t, 'shape', S[t], 'held', bool(theirs['held'].get(t)), 'max msgs', maxmsg, 'median items asked(SEG)', statistics.median(per[t]),
          f'A {sum(r["passed"] for r in A)}/{len(A)}  B {sum(r["passed"] for r in B)}/{len(B)}', 'B agents', collections.Counter(r['agent'] for r in B).most_common(3))
# VenusWing first questions sample
vw = [r for r in runs if r['agent'] == 'VenusWing' and S[r['task']] > 1]
c = collections.Counter()
for r in vw:
    for m, rep in r['steps']:
        if width(m)[0]:
            segw = sum(len(p) for _, p in parse(m)) if parse(m) else 0
            c[(width(m)[0], segw, m[:150])] += 1
            break
print('VenusWing first property questions (mine, segment, text):')
for k, v in c.most_common(12): print('  ', v, k)
