import pickle, collections, statistics, sys
sys.path.insert(0, '.')
from stats import mean, t_ci, boot, mh_rd
from seg import parse
from pacelabels import shapes
from width import width
from firstq import compare, show, first_w
for race in (49, 50, 51):
    runs = pickle.load(open(f'mine{race}.pkl', 'rb'))
    S = shapes(runs)
    per = collections.defaultdict(list)
    for r in runs:
        msgs = [parse(m) for m, rep in r['steps']]
        msgs = [a for a in msgs if a]
        r['segfirst'] = sum(len(p) for _, p in msgs[0]) if msgs else 0
        r['fw'] = first_w(r)
        per[r['task']].append(len({i for a in msgs for i, _ in a}))
    seg_several = [t for t, v in per.items() if statistics.median(v) >= 2]
    cart_several = [t for t in per if S[t] > 1]
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    print(f'== race {race}: SEGMENT several {len(seg_several)}, cart several {len(cart_several)}, both {len(set(seg_several) & set(cart_several))}')
    show('p3-style: SEGMENT first, SEGMENT several, all agents', compare(by, seg_several, lambda r: r['segfirst'] >= 2, lambda r: 0 < r['segfirst'] < 2))
    show('my parser first, SEGMENT several, all agents', compare(by, seg_several, lambda r: r['fw'] >= 2, lambda r: r['fw'] == 1))
    show('SEGMENT first, cart several, all agents', compare(by, cart_several, lambda r: r['segfirst'] >= 2, lambda r: 0 < r['segfirst'] < 2))
    show('my parser first, cart several, all agents', compare(by, cart_several, lambda r: r['fw'] >= 2, lambda r: r['fw'] == 1))
    # disagreement between parsers on first width class
    dis = collections.Counter()
    for t in cart_several:
        for r in by[t]:
            a = 'S' if r['fw'] >= 2 else '1' if r['fw'] == 1 else '0'
            b = 'S' if r['segfirst'] >= 2 else '1' if r['segfirst'] == 1 else '0'
            if a != b: dis[(r['agent'], a, b)] += 1
    print('   parser disagreements (agent, mine, segment):', dis.most_common(8))
