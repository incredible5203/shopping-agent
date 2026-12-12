"""Stricter null for the consistency test: shuffle per-agent outcomes within (task, point), so a point that is always
or never answered cannot make groups pure; purity beyond that comes from the earlier property's identity."""
import sys, collections, random
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-3/scripts')
import vlib as V
import capture_consistency as CC
rng = random.Random(5)
for race in (49, 50, 51):
    for sp_ in (('several', 'confused'), ('one', 'nopref')):
        G = CC.groups_for(race, sp_)
        keys, pool = [], collections.defaultdict(list)
        npts = collections.Counter()
        for k, obs in G.items():
            per = {}
            for a, ok in obs:
                per.setdefault(a, ok)
            if len(per) < 2:
                continue
            keys.append((k, len(per), list(per.values())))
            pool[(k[0], k[1])].extend(per.values())
            npts[(k[0], k[1])] += 1
        if not keys:
            continue
        # only (task, point) cells with >= 2 groups carry information under this null
        inf = [x for x in keys if npts[(x[0][0], x[0][1])] >= 2]
        pure = sum(len(set(v)) == 1 for _, _, v in inf)
        sims = []
        for _ in range(3000):
            sh = {c: rng.sample(v, len(v)) for c, v in pool.items()}
            idx = collections.Counter(); p = 0
            for k, n, _ in inf:
                c = (k[0], k[1])
                vals = sh[c][idx[c]: idx[c] + n]; idx[c] += n
                p += len(set(vals)) == 1
            sims.append(p)
        sims.sort()
        tot = len(inf)
        if tot:
            pval = sum(s >= pure for s in sims) / len(sims)
            print(f'race {race} {sp_[0]:7s} {sp_[1]:8s}: groups in (task, point) cells with >=2 earlier names {tot:3d}; pure {pure} ({pure / tot:.0%}); '
                  f'null within (task, point) mean {sum(sims) / len(sims) / tot:.0%}, one-sided p {pval:.3f}')
