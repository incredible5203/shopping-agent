# Pairwise first-property-per-item agreement and first-message agreement, with task-level bootstrap.
import pickle, collections, sys, itertools, random
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-1')
from lanes import *
BAD = {('r51', 'train', '5E2LP6En')}

def runs_by(runs, name):
    out = collections.defaultdict(dict)   # task -> {(agent, val8): run}
    for r in runs:
        v = r['validator'][:8]
        if (name, r['agent'], v) in BAD:
            continue
        out[r['task']][(r['agent'], v)] = r
    return out

def pair_stats(ra, rb):
    qa, qb = run_questions(ra), run_questions(rb)
    la, lb = per_item(qa), per_item(qb)
    items = []
    for a, b in align(la, lb):
        if la[a] and lb[b]:
            items.append(la[a][0] == lb[b][0])
    fm = None
    if qa and qb:
        (ka, sa, laba, ia), (kb, sb, labb, ib) = qa[0], qb[0]
        same_item = bool(align({ia: [1]}, {ib: [1]}))
        fm = (same_item, same_item and laba[0] == labb[0], same_item and laba == labb, sa, sb)
    return items, fm

def collect(name, A, B, shape_of, which):
    runs = pickle.load(open(f'{D}/{name}.pkl', 'rb'))
    by = runs_by(runs, name)
    per_task = {}
    for t, d in by.items():
        if shape_of.get(t) != which:
            continue
        ka = [k for k in d if k[0] == A]
        kb = [k for k in d if k[0] == B]
        if A == B:
            prs = list(itertools.combinations(sorted(ka), 2))
        else:
            prs = [(x, y) for x in ka for y in kb]
        acc = []
        fms = []
        for x, y in prs:
            items, fm = pair_stats(d[x], d[y])
            acc += items
            if fm: fms.append(fm)
        if acc or fms:
            per_task[t] = (acc, fms)
    return per_task

def summarize(pt):
    n = sum(len(a) for a, _ in pt.values()); s = sum(sum(a) for a, _ in pt.values())
    f = [fm for _, fms in pt.values() for fm in fms]
    fi = sum(1 for x in f if x[0]); fp = sum(1 for x in f if x[1]); fl = sum(1 for x in f if x[2])
    return n, s, len(f), fi, fp, fl

def task_rate(pt, key='items'):
    # per-task mean of item agreement (pairs pooled within the task), for task-level bootstrap
    out = {}
    for t, (a, fms) in pt.items():
        if key == 'items' and a:
            out[t] = sum(a) / len(a)
        elif key == 'fm1' and fms:
            out[t] = sum(x[1] for x in fms) / len(fms)
        elif key == 'fml' and fms:
            out[t] = sum(x[2] for x in fms) / len(fms)
    return out

def boot_diff(r1, r2, n=4000, seed=7):
    ts = sorted(set(r1) & set(r2))
    rng = random.Random(seed)
    obs = sum(r1[t] - r2[t] for t in ts) / len(ts)
    ds = []
    for _ in range(n):
        smp = [rng.choice(ts) for _ in ts]
        ds.append(sum(r1[t] - r2[t] for t in smp) / len(smp))
    ds.sort()
    lo, hi = ds[int(0.025 * n)], ds[int(0.975 * n)]
    pos = sum(1 for t in ts if r1[t] > r2[t]); neg = sum(1 for t in ts if r1[t] < r2[t])
    return obs, lo, hi, len(ts), pos, neg

if __name__ == '__main__':
    for name in ('r50', 'r51'):
        sh = pickle.load(open(f'{D}/{name}_shape.pkl', 'rb'))
        print('=' * 10, name)
        res = {}
        for which in ('several', 'one'):
            for A, B in (('sasu_v8', 'sasu_v8'), ('train', 'train'), ('sasu_v8', 'train')):
                pt = collect(name, A, B, sh, which)
                res[(which, A, B)] = pt
                n, s, nf, fi, fp, fl = summarize(pt)
                if n == 0 and nf == 0:
                    continue
                print(f'  {which:8s} {A+"-"+B:18s} items {n:4d} same first {s/max(1,n):6.1%} | first msg pairs {nf:4d} same item {fi/max(1,nf):6.1%} same first prop {fp/max(1,nf):6.1%} same list {fl/max(1,nf):6.1%}')
        for which in ('several', 'one'):
            x = res.get((which, 'sasu_v8', 'train')); w = res.get((which, 'sasu_v8', 'sasu_v8'))
            for key in ('items', 'fm1', 'fml'):
                o, lo, hi, nt, pos, neg = boot_diff(task_rate(w, key), task_rate(x, key))
                print(f'  {which:8s} within-sasu minus cross [{key}]: {o:+.3f}  95% CI [{lo:+.3f}, {hi:+.3f}]  tasks {nt}  within>cross {pos}  within<cross {neg}')
        pickle.dump({k: v for k, v in res.items()}, open(f'{D}/{name}_pairs.pkl', 'wb'))
