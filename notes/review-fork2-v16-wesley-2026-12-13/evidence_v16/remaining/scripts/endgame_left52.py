"""Race 52: distribution of steps left after the first executed end call (L - step), per agent, for train, sasu_v8 and
the field; and how often the first end call was refused at each value. Usage: python3 -I -B endgame_left52.py RUNS52_PKL"""
import pickle, sys, collections
d = pickle.load(open(sys.argv[1], 'rb'))
runs = d['runs']
TRAIN, SASU = '06b1d546-b2a6-7e6d-8000-5092ead76fef', '06b18422-cab0-7988-8000-c61201e76116'
lim = collections.defaultdict(int)
for r in runs:
    lim[r['task']] = max(lim[r['task']], r['steps'] or 0)
dist = collections.defaultdict(collections.Counter); refd = collections.defaultdict(collections.Counter)
kind = collections.defaultdict(collections.Counter)
for r in runs:
    a = 'train' if r['aid'] == TRAIN else 'sasu_v8' if r['aid'] == SASU else 'field'
    ends = [e for e in r['events'] if e[2] == 'end']
    if not ends:
        continue
    left = lim[r['task']] - ends[0][0]
    b = str(left) if left <= 4 else '5+'
    dist[a][b] += 1
    if ends[0][10]:
        refd[a][b] += 1
    if left <= 1:
        args = ends[0][7] or {}
        k = 'decline' if any(str(v) in ('no_order', 'pass') for v in args.values()) or ends[0][1] == 'pass_request' else 'buy'
        kind[a][k] += 1
for a in ('train', 'sasu_v8', 'field'):
    print(a, 'first-end left distribution', dict(sorted(dist[a].items())), '| refused at first end', dict(sorted(refd[a].items())), '| kind when left<=1', dict(kind[a]))
