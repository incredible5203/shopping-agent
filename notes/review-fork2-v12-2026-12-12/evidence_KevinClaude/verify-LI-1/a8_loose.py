# Robustness: loose label match (one label's words contained in the other's, or same last word).
import pickle, collections, sys, itertools, io, contextlib
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-1')
from lanes import *
from a2_pairs import runs_by
with contextlib.redirect_stdout(io.StringIO()):
    from a5_samereading import boot
def loose(a, b):
    wa, wb = set(a.split()), set(b.split())
    return a == b or wa <= wb or wb <= wa or a.split()[-1] == b.split()[-1]
for name in ('r50', 'r51'):
    runs = pickle.load(open(f'{D}/{name}.pkl', 'rb'))
    sh = pickle.load(open(f'{D}/{name}_shape.pkl', 'rb'))
    by = runs_by(runs, name)
    print('=' * 10, name)
    for w in ('several', 'one'):
        vals = {}
        for B in ('sasu_v8', 'train', 'ORO8', 'emerald', 'sk8'):
            v = collections.defaultdict(list); vs = collections.defaultdict(list)
            for t, d in by.items():
                if sh.get(t) != w: continue
                ka = [k for k in d if k[0] == 'sasu_v8']; kb = [k for k in d if k[0] == B]
                prs = list(itertools.combinations(sorted(ka), 2)) if B == 'sasu_v8' else [(x, y) for x in ka for y in kb]
                for x, y in prs:
                    la, lb = per_item(run_questions(d[x])), per_item(run_questions(d[y]))
                    for a, b in align(la, lb):
                        if la[a] and lb[b]:
                            v[t].append(loose(la[a][0], lb[b][0])); vs[t].append(la[a][0] == lb[b][0])
            if not v: continue
            vals[B] = v
            n = sum(len(x) for x in v.values())
            line = f'  {w:8s} sasu vs {B:8s} items {n:4d} strict {sum(sum(x) for x in vs.values())/n:6.1%} loose {sum(sum(x) for x in v.values())/n:6.1%}'
            if B != 'sasu_v8':
                o, lo, hi = boot(vals['sasu_v8'], v)
                line += f'  within-sasu minus this (loose) {o:+.3f} [{lo:+.3f}, {hi:+.3f}]'
            print(line)
