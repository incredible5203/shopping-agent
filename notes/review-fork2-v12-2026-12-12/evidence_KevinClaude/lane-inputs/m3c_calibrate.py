# Calibration of the reply model: expected reveals from each run's ACTUAL questions (pattern -> reveal probability)
# against the run's actual heard points; race-51 several-item tasks.
import sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/tools')
import core
sys.path.insert(0, "/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs"); sys.dont_write_bytecode = True
from m3_simulate import dist
name = 'r51'
runs = core.load(name); task, _ = core.prepare(runs)
agg = collections.defaultdict(collections.Counter)
for t, info in task.items():
    if not info['several']:
        continue
    wmap, _ = core.clusters(info)
    pc = core.point_cluster(info, wmap)
    for r in info['runs']:
        if r['agent'] not in ('train', 'sasu_v8'):
            continue
        tag = r['agent'] + ('-outage' if r['agent'] == 'train' and r['validator'].startswith('5E2L') else '')
        exp = 0.0
        told = set()
        for i, props, iw, kind, heard in core.asked_sequence(r):
            c = core.cluster_of(iw, wmap)
            pat = ''.join('P' if (p in pc and pc[p] in (None, c) and (c, p) not in told) else 'N' for p in props)
            d = dist(name, pat)
            for o, pr in d.items():
                if isinstance(o, tuple):
                    exp += pr
            # actual told (to avoid recounting): points named that were revealed
            for p in props:
                if p in heard and p in pc:
                    told.add((c, p))
        act = len({p for p in r['heard'] if p in pc})
        act_named = len({p for (c, p) in told})
        agg[tag]['runs'] += 1
        agg[tag]['expected from actual questions'] += exp
        agg[tag]['actual heard points'] += act
        agg[tag]['actual heard points named in a question'] += act_named
for tag, s in sorted(agg.items()):
    n = s['runs']
    print(f"{tag:14s} runs {n:3d}  expected from its own questions {s['expected from actual questions'] / n:.3f}  actual heard {s['actual heard points'] / n:.3f}  of which named in the question {s['actual heard points named in a question'] / n:.3f}")
