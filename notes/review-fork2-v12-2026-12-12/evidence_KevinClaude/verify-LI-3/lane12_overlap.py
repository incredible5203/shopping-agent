# Are train's lane[1] and lane[2] observations (several-item items holding a known point) the same items?
import sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/tools')
import core
for name in ('r50', 'r51'):
    runs = core.load(name); task, _ = core.prepare(runs)
    l1 = l2 = both = 0
    for t, info in task.items():
        if not info['several']: continue
        wmap, _ = core.clusters(info)
        pc = core.point_cluster(info, wmap)
        held_items = {c for c in pc.values() if c is not None}
        for r in info['runs']:
            if r['agent'] != 'train': continue
            if name == 'r51' and r['validator'].startswith('5E2L'): continue
            for c, seq in core.per_item(r, wmap)[0].items():
                if c not in held_items: continue
                l1 += len(seq) >= 2; l2 += len(seq) >= 3; both += len(seq) >= 3
    print(name, 'train items with lane[1] observed', l1, 'with lane[2] observed', l2, '(every lane[2] item also has lane[1])')
