"""List race-50 tasks where train v1 and sasu_v8 differ in passes; per-agent pass counts for counterfactual agents."""
import pickle, collections, os
HERE = os.path.dirname(os.path.abspath(__file__))
E = pickle.load(open(os.path.join(HERE, 'compact50.pkl'), 'rb'))
items = pickle.load(open(os.path.join(HERE, '..', 'paired50', 'itemcount.pkl'), 'rb'))
P = collections.defaultdict(lambda: collections.defaultdict(list))
for e in E: P[e['agent']][e['task']].append((e['run'], e['passed'], e['cat'], e['term'], e['steps'], len(e['msgs'])))
tot = {a: sum(p for t in P[a] for _, p, *_ in P[a][t]) for a in P}
print('totals', sorted(tot.items(), key=lambda x: -x[1]))
disc = []
for t in sorted(P['train']):
    tr = sum(x[1] for x in P['train'][t]); sa = sum(x[1] for x in P['sasu_v8'][t])
    if tr != sa: disc.append((t, items[t], tr, sa, tr - sa))
print(len(disc), 'discordant; worse', sum(d[4] < 0 for d in disc), 'better', sum(d[4] > 0 for d in disc), 'net', sum(d[4] for d in disc))
CF = ['Star', 'ORO8', 'WinWinWin', 'Tidewater', 'MINATO', 'cruz']
print('task items train sasu diff | ' + ' '.join(CF) + ' | field(13 others excl train)')
for t, n, tr, sa, d in disc:
    fld = sum(p for a in P if a != 'train' for _, p, *_ in P[a][t]); nf = sum(len(P[a][t]) for a in P if a != 'train')
    print(t, n, tr, sa, '%+d' % d, '|', ' '.join(str(sum(x[1] for x in P[a][t])) for a in CF), '| %d/%d' % (fld, nf))
pickle.dump(disc, open(os.path.join(HERE, 'disc.pkl'), 'wb'))
