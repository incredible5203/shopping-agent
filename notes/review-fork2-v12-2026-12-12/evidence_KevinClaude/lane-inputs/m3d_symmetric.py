# (3) symmetric variant: both agents' lanes cut to what both observe (lane[0] of each item, the run's item order),
# every deeper position and every unasked item imputed with the same rates (the source's observed per-position point
# rates, several-item tasks of races 50-51), v12's schedule and v8's schedule, race-51 reply behaviour.
import sys, collections, random
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/tools')
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs')
import core
from m3_simulate import simulate, RATES
name = sys.argv[1] if len(sys.argv) > 1 else 'r51'
runs = core.load(name); task, _ = core.prepare(runs)
res = collections.defaultdict(lambda: collections.defaultdict(list))
for t, info in sorted(task.items()):
    if not info['several']:
        continue
    wmap, _ = core.clusters(info)
    pc = core.point_cluster(info, wmap)
    held_items = {c for c in pc.values() if c is not None}
    qmsgs = [sum(1 for (m, _) in r['pairs'] if core.questions(m)) for r in info['runs'] if r['agent'] in ('train', 'sasu_v8')]
    M = max(qmsgs) if qmsgs else 0
    if M == 0:
        continue
    all_items = sorted({c for r in info['runs'] if r['agent'] in ('train', 'sasu_v8') for c in core.per_item(r, wmap)[0] if c is not None})
    for r in info['runs']:
        if r['agent'] not in ('train', 'sasu_v8'):
            continue
        if name == 'r51' and r['agent'] == 'train' and r['validator'].startswith('5E2L'):
            continue
        ln, first = core.per_item(r, wmap)
        order = [c for c in sorted((c for c in ln if c is not None), key=lambda c: first[c])] + [c for c in all_items if c not in ln]
        rng = random.Random(hash((t, r['validator'], r['agent'])) & 0xffffffff)
        acc = collections.defaultdict(list)
        for rep in range(60):
            lanes = {}
            for c in order:
                seq = []
                if c in ln and ln[c]:
                    p = ln[c][0]
                    seq.append((p, 'P' if (p in pc and pc[p] in (None, c)) else 'N'))
                while len(seq) < 4:
                    k = len(seq)
                    ok = (c in held_items) or not held_items
                    seq.append((f'?{k}', 'P' if (ok and held_items and rng.random() < RATES['sasu_v8'][k]) else 'N'))
                lanes[c] = tuple(seq)
            for sched in ('v12', 'v8'):
                acc[sched].append(simulate(name, lanes, order, M, sched))
        for sched, v in acc.items():
            res[(r['agent'], sched)][t].append(sum(v) / len(v))
common = set.intersection(*[set(v) for v in res.values()])
print(f'{name} several-item tasks {len(common)}: expected held-back points per run, lanes cut to lane[0] + the same imputation')
for k in sorted(res):
    vals = [sum(v) / len(v) for t, v in res[k].items() if t in common]
    print(f'   {k[0]:8s} schedule {k[1]:4s} per run {sum(vals) / len(vals):.3f}  total over tasks {sum(vals):6.2f}')
# task-level paired comparison under v12's schedule
tr = res[('train', 'v12')]; sa = res[('sasu_v8', 'v12')]
d = [(sum(tr[t]) / len(tr[t])) - (sum(sa[t]) / len(sa[t])) for t in common]
print(f'   train - sasu under v12 schedule: mean {sum(d) / len(d):+.3f} per run; tasks train higher {sum(1 for x in d if x > 1e-9)}, lower {sum(1 for x in d if x < -1e-9)}')
