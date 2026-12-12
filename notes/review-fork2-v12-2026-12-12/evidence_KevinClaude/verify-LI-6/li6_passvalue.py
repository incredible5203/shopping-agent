# Rough pass value of one more held-back pair in several-item tasks: pass rate by the number of known points a run
# did not hear (whole field), and within-task (same task, runs that heard k vs k+1 known points).
import sys, pickle, collections
sys.dont_write_bytecode = True
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-6'
for name in ('r50', 'r51'):
    tasks = pickle.load(open(f'{W}/{name}_tasks.pkl', 'rb'))
    by = collections.defaultdict(lambda: [0, 0])
    within = [0.0, 0]
    for t, info in tasks.items():
        if not info['several'] or not info['points']:
            continue
        pts = set(info['points'])
        grp = collections.defaultdict(list)
        for r in info['runs']:
            heard = {p for kind, h in r['cls'] if kind == 'requirement' for p in h if p in pts}
            miss = len(pts) - len(heard)
            by[min(miss, 4)][0] += 1; by[min(miss, 4)][1] += r['passed']
            grp[len(heard)].append(r['passed'])
        ks = sorted(grp)
        for a, b in zip(ks, ks[1:]):
            if b == a + 1:
                ra = sum(grp[a]) / len(grp[a]); rb = sum(grp[b]) / len(grp[b])
                w = min(len(grp[a]), len(grp[b]))
                within[0] += w * (rb - ra); within[1] += w
    print(name, 'pass rate by known points not heard:', {k: f'{v[1]}/{v[0]} = {v[1] / v[0]:.3f}' for k, v in sorted(by.items())})
    print(name, f'within-task pass-rate step for one more known point heard (weighted): {within[0] / max(1, within[1]):+.3f}  (pairs of adjacent counts, weight {within[1]})')
