"""Race 50: every harvested agent vs the 4-agent task-level sasu cohort mean, by band, with z under H0c
(sd = sqrt(sum_t s_t^2 * (1+1/K)) over the band's tasks). Also first-message identity train vs Star by band."""
import pickle, os, collections, statistics as st, math
HERE = os.path.dirname(os.path.abspath(__file__)); R1 = os.path.dirname(HERE)
E = pickle.load(open(os.path.join(HERE, 'eps.pkl'), 'rb'))
items = pickle.load(open(f'{R1}/rc4-alt/r50.pkl', 'rb'))['items']
Y = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0])); M = collections.defaultdict(lambda: collections.defaultdict(set))
for e in E:
    if e['race'] != 50: continue
    Y[e['agent']][e['task']][e['run']] = int(e['passed'])
    if e.get('m1'): M[e['agent']][e['task']].add(e['m1'])
COH = ['sasu_v8', 'ORO8', 'WinWinWin', 'Tidewater']; K = len(COH)
T = sorted(Y['sasu_v8'])
B = {'all': T, 'single': [t for t in T if items[t] == 1], 'multi': [t for t in T if items[t] >= 2]}
y = lambda a, t: sum(Y[a][t])
sd = {}
for b, ts in B.items():
    s2 = 0
    for t in ts:
        v = [y(a, t) for a in COH]; m = st.mean(v); s2 += sum((x - m) ** 2 for x in v) / (K - 1)
    sd[b] = math.sqrt(s2 * (1 + 1 / K))
print('H0c SD per band:', {b: round(v, 2) for b, v in sd.items()})
for a in sorted(Y, key=lambda a: -sum(y(a, t) for t in T)):
    row = []
    for b, ts in B.items():
        dd = sum(y(a, t) - st.mean(y(c, t) for c in COH) for t in ts)
        row.append(f'{b} {sum(y(a,t) for t in ts):3d} ({dd:+6.2f}, z {dd/sd[b]:+.2f})')
    print(f'{a:12s}' + ' | '.join(row) + ('  [cohort]' if a in COH else ''))
for b, ts in B.items():
    print('train~Star first-message identity', b, sum(1 for t in ts if M['train'][t] & M['Star'][t]), '/', len(ts))
