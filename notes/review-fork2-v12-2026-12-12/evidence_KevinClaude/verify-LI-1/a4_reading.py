# Reading before the first message: count and identity of listings opened (full records), within vs cross.
import pickle, collections, sys, itertools, statistics, json, re
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-1')
from lanes import *
from a2_pairs import runs_by
OPEN = {'inspectOffer', 'offerRead', 'examine_offer', 'read', 'TechnicalData', 'itemInspect', 'DescribeItem', 'match_up_items', 'optionsLineUp', 'listingsLineUp'}
def before_first(r):
    ids = []; step = None; calls = 0
    for st in r['steps']:
        if st[4]:
            step = st[0]; break
        calls += 1
        if st[1] in OPEN and isinstance(st[2], dict):
            ids += IDRE.findall(json.dumps(st[2]))
    return ids, step, calls
for name in ('r50', 'r51'):
    runs = pickle.load(open(f'{D}/{name}.pkl', 'rb'))
    sh = pickle.load(open(f'{D}/{name}_shape.pkl', 'rb'))
    by = runs_by(runs, name)
    print('=' * 10, name)
    for w in ('several', 'one', None):
        for ag in ('sasu_v8', 'train', 'emerald', 'sk8', 'ORO8', 'WinWinWin'):
            rs = [d[k] for t, d in by.items() for k in d if k[0] == ag and (w is None or sh.get(t) == w)]
            if not rs: continue
            bf = [before_first(r) for r in rs]
            withmsg = [b for b in bf if b[1] is not None]
            if not withmsg: continue
            print(f'  {str(w):8s} {ag:10s} runs {len(rs):3d} with a message {len(withmsg):3d}  opened before 1st msg: median {statistics.median(len(set(b[0])) for b in withmsg):4.1f} mean {statistics.mean(len(set(b[0])) for b in withmsg):5.2f}  1st msg step median {statistics.median(b[1] for b in withmsg)}')
    # identity overlap of opened listings before the first message
    for w in ('several', 'one'):
        acc = collections.defaultdict(list)
        for t, d in by.items():
            if sh.get(t) != w: continue
            keys = sorted(d)
            for x, y in itertools.combinations(keys, 2):
                if {x[0], y[0]} <= {'sasu_v8', 'train'}:
                    kind = 'x' if x[0] != y[0] else 'same:' + x[0]
                    a = set(before_first(d[x])[0]); b = set(before_first(d[y])[0])
                    if a and b:
                        acc[kind].append((len(a & b) / len(a | b), a == b))
        for k, v in sorted(acc.items()):
            print(f'  {w:8s} {k:14s} pairs {len(v):4d}  Jaccard of opened sets mean {statistics.mean(j for j, _ in v):.3f}  identical sets {sum(e for _, e in v) / len(v):.1%}')
