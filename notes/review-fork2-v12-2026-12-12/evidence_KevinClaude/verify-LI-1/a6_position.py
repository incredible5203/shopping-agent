# Per-item first-property agreement split by whether the item was the first asked in BOTH runs, or a later item.
import pickle, collections, sys, itertools
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-1')
from lanes import *
from a2_pairs import runs_by
def per_item_pos(r):
    qs = run_questions(r)
    lanes = per_item(qs)
    order = list(lanes)
    return lanes, order
for name in ('r50', 'r51'):
    runs = pickle.load(open(f'{D}/{name}.pkl', 'rb'))
    sh = pickle.load(open(f'{D}/{name}_shape.pkl', 'rb'))
    by = runs_by(runs, name)
    print('=' * 10, name)
    agents = ['train', 'emerald', 'sk8', 'ORO8', 'WinWinWin', 'Star']
    for B in ['sasu_v8'] + agents:
        acc = collections.defaultdict(lambda: [0, 0])
        for t, d in by.items():
            if sh.get(t) != 'several': continue
            ka = [k for k in d if k[0] == 'sasu_v8']; kb = [k for k in d if k[0] == B]
            prs = list(itertools.combinations(sorted(ka), 2)) if B == 'sasu_v8' else [(x, y) for x in ka for y in kb]
            for x, y in prs:
                la, oa = per_item_pos(d[x]); lb, ob = per_item_pos(d[y])
                for a, b in align(la, lb):
                    if not (la[a] and lb[b]): continue
                    pa, pb = oa.index(a), ob.index(b)
                    cls = 'both first' if pa == 0 and pb == 0 else ('both later' if pa > 0 and pb > 0 else 'mixed')
                    acc[cls][0] += 1; acc[cls][1] += la[a][0] == lb[b][0]
        if not acc: continue
        print(f'  sasu_v8 vs {B:10s} ' + '  '.join(f'{c}: {acc[c][1]/max(1,acc[c][0]):6.1%} ({acc[c][0]:3d})' for c in ('both first', 'both later', 'mixed')))
