"""Adversarial test of 'implies dense hidden decoys': if capture comes from fixed per-task decoys, the same earlier
property in front of the same point should capture consistently across agents (pure groups). If capture is a
per-message draw, groups are mixed. Questions: stacked, exactly one item-matched point at position 1 (one property
before it). Group = (task, point, earlier property). Expected purity under per-message random capture is computed by
permuting outcomes within each task (keeps the task's capture rate)."""
import sys, collections, random
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-3/scripts')
import vlib as V
rng = random.Random(11)

def groups_for(race, shape_pool):
    runs, by, shp, sp = V.build(race)
    tasks = V.task_table(runs, by, shp)
    G = collections.defaultdict(list)
    for r in runs:
        task = tasks[r['task']]
        if (task['shape'], task['pool']) != shape_pool or task['pacing_n'] >= 3:
            continue
        for asks, ce in zip(r['asks'], r['cls']):
            if len(asks) < 2:
                continue
            st = [V.status(task, p, iw) for p, iw in asks]
            pts = [i for i, (s, h) in enumerate(st) if s == 'point']
            if len(pts) != 1 or pts[0] != 1:
                continue
            ok = V.answered(ce, st[1][1])
            G[(r['task'], st[1][1], asks[0][0])].append((r['agent'], ok))
    return G

def purity(G, min_agents=2):
    pure = tot = 0
    for k, obs in G.items():
        agents = {a for a, _ in obs}
        if len(agents) < min_agents:
            continue
        # one observation per agent (first) to avoid the fixed per-agent draw counting twice
        per = {}
        for a, ok in obs:
            per.setdefault(a, ok)
        vals = list(per.values())
        tot += 1
        pure += len(set(vals)) == 1
    return pure, tot

for race in (49, 50, 51):
    for sp_ in (('several', 'confused'), ('one', 'nopref')):
        G = groups_for(race, sp_)
        pure, tot = purity(G)
        if not tot:
            continue
        # permutation null: shuffle per-agent outcomes within task
        by_task = collections.defaultdict(list)
        keys = []
        for k, obs in G.items():
            per = {}
            for a, ok in obs:
                per.setdefault(a, ok)
            if len(per) < 2:
                continue
            keys.append((k, list(per.keys())))
            by_task[k[0]].extend(per.values())
        sims = []
        for _ in range(2000):
            pools = {t: rng.sample(v, len(v)) for t, v in by_task.items()}
            idx = collections.Counter()
            p = 0
            for (k, agents) in keys:
                t = k[0]
                vals = pools[t][idx[t]: idx[t] + len(agents)]
                idx[t] += len(agents)
                p += len(set(vals)) == 1
            sims.append(p)
        sims.sort()
        allv = [v for vs in by_task.values() for v in vs]
        print(f'race {race} {sp_[0]:7s} {sp_[1]:8s}: groups with >=2 agents {tot:3d}, pure {pure:3d} ({pure / tot:.0%}); '
              f'null (within-task shuffle) mean {sum(sims) / len(sims) / tot:.0%}, 97.5th pct {sims[int(0.975 * len(sims))] / tot:.0%}; '
              f'overall answered {sum(allv) / len(allv):.0%} of {len(allv)}')
