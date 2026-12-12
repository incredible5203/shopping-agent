# Task-bootstrap CI for first-property agreement on the item each run asked first (no shopper reply before it).
import pickle, collections, sys, itertools, random
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-1')
from lanes import *
from a2_pairs import runs_by
from a5_samereading import boot
def first_item_first_prop(r):
    qs = run_questions(r)
    if not qs: return None
    return qs[0][3], qs[0][2][0]
for name in ('r50', 'r51'):
    runs = pickle.load(open(f'{D}/{name}.pkl', 'rb'))
    sh = pickle.load(open(f'{D}/{name}_shape.pkl', 'rb'))
    by = runs_by(runs, name)
    print('=' * 10, name)
    for w in ('several', 'one'):
        vals = collections.defaultdict(lambda: collections.defaultdict(list))
        for t, d in by.items():
            if sh.get(t) != w: continue
            for B in ('sasu_v8', 'train', 'emerald', 'sk8', 'ORO8', 'WinWinWin'):
                ka = [k for k in d if k[0] == 'sasu_v8']; kb = [k for k in d if k[0] == B]
                prs = list(itertools.combinations(sorted(ka), 2)) if B == 'sasu_v8' else [(x, y) for x in ka for y in kb]
                for x, y in prs:
                    fa, fb = first_item_first_prop(d[x]), first_item_first_prop(d[y])
                    if not fa or not fb: continue
                    if not align({fa[0]: [1]}, {fb[0]: [1]}): continue   # same item asked first
                    vals[B][t].append(fa[1] == fb[1])
        for B in vals:
            n = sum(len(v) for v in vals[B].values()); s = sum(sum(v) for v in vals[B].values())
            line = f'  {w:8s} sasu vs {B:10s} same item first: pairs {n:4d} same first prop {s/max(1,n):6.1%}'
            if B != 'sasu_v8':
                o, lo, hi = boot(vals['sasu_v8'], vals[B])
                line += f'   within-sasu minus this {o:+.3f} [{lo:+.3f}, {hi:+.3f}]'
            print(line)
