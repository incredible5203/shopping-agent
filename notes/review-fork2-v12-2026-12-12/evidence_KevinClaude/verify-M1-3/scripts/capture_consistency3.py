"""Confound check: identical message texts from forked agents could make groups pure under any deterministic
classifier. Keep, per group, one observation per distinct normalised message text, and test purity on groups with
>= 2 distinct texts; null = shuffle within (task, point)."""
import sys, collections, random, re
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-3/scripts')
import vlib as V
import replay as RP
rng = random.Random(9)
def norm(m):
    return ' '.join(re.sub(r'[^a-z0-9 ]', ' ', m.lower()).split())
for race in (49, 50, 51):
    runs, by, tasks = RP.data(race)
    for sp_ in (('several', 'confused'), ('one', 'nopref')):
        G = collections.defaultdict(dict)
        for r in runs:
            task = tasks[r['task']]
            if (task['shape'], task['pool']) != sp_ or task['pacing_n'] >= 3:
                continue
            for (m, _), asks, ce in zip(r['pairs'], r['asks'], r['cls']):
                if len(asks) < 2:
                    continue
                st = [V.status(task, p, iw) for p, iw in asks]
                pts = [i for i, (s, h) in enumerate(st) if s == 'point']
                if len(pts) != 1 or pts[0] != 1:
                    continue
                G[(r['task'], st[1][1], asks[0][0])].setdefault(norm(m), V.answered(ce, st[1][1]))
        keys = [(k, list(v.values())) for k, v in G.items() if len(v) >= 2]
        if not keys:
            continue
        pure = sum(len(set(v)) == 1 for _, v in keys)
        pool = collections.defaultdict(list)
        for k, v in keys:
            pool[(k[0], k[1])].extend(v)
        sims = []
        for _ in range(3000):
            sh = {c: rng.sample(v, len(v)) for c, v in pool.items()}
            idx = collections.Counter(); p = 0
            for k, v in keys:
                c = (k[0], k[1]); vals = sh[c][idx[c]: idx[c] + len(v)]; idx[c] += len(v)
                p += len(set(vals)) == 1
            sims.append(p)
        pval = sum(s >= pure for s in sims) / len(sims)
        print(f'race {race} {sp_[0]:7s} {sp_[1]:8s}: groups with >=2 distinct message texts {len(keys):3d}; pure {pure} ({pure / len(keys):.0%}); '
              f'null within (task, point) mean {sum(sims) / len(sims) / len(keys):.0%}; one-sided p {pval:.3f}')
