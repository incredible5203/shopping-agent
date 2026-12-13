"""Race 52: runs whose first executed end call had 0 or 1 steps left: the last 7 events before it, train and sasu_v8.
Usage: python3 -I -B endgame_last0.py RUNS52_PKL"""
import pickle, sys, collections, json
d = pickle.load(open(sys.argv[1], 'rb'))
runs = d['runs']
TRAIN, SASU = '06b1d546-b2a6-7e6d-8000-5092ead76fef', '06b18422-cab0-7988-8000-c61201e76116'
lim = collections.defaultdict(int)
for r in runs:
    lim[r['task']] = max(lim[r['task']], r['steps'] or 0)
seqs = collections.defaultdict(collections.Counter)
for r in runs:
    a = 'train' if r['aid'] == TRAIN else 'sasu_v8' if r['aid'] == SASU else None
    if not a:
        continue
    ends = [e for e in r['events'] if e[2] == 'end']
    if not ends:
        print(a, r['task'], 'no end call'); continue
    left = lim[r['task']] - ends[0][0]
    if left > 1:
        continue
    prev = [e for e in r['events'] if e[0] < ends[0][0]][-7:]
    s = ' '.join(e[2] for e in prev)
    seqs[a][' '.join(e[2] for e in prev[-4:])] += 1
    print(f"{a:7} left={left} {r['task']} {r['validator'][:6]} {r['family'][:6]} pass={int(r['passed'])} {r['category']} refused={int(ends[0][10])} | " + ' > '.join(f"{e[0]}:{e[2]}{'(' + str(len(e[5])) + ')' if e[5] is not None else ''}" for e in prev) + f" > {ends[0][0]}:END {json.dumps(ends[0][7])[:50]}")
for a in seqs:
    print(a, seqs[a].most_common(8))
