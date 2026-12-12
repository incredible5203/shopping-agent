# Point rate by observed lane position on several-item items that hold a known point (category known), races 50+51.
import sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/tools')
import core
rate = collections.defaultdict(collections.Counter)
for name in ('r50', 'r51'):
    runs = core.load(name); task, _ = core.prepare(runs)
    for t, info in task.items():
        if not info['several']:
            continue
        wmap, _ = core.clusters(info)
        pc = core.point_cluster(info, wmap)
        held_items = {c for c in pc.values() if c is not None}
        for r in info['runs']:
            if r['agent'] not in ('train', 'sasu_v8'):
                continue
            if name == 'r51' and r['agent'] == 'train' and r['validator'].startswith('5E2L'):
                continue
            for c, seq in core.per_item(r, wmap)[0].items():
                if c not in held_items:
                    continue
                for k, p in enumerate(seq[:4]):
                    rate[(r['agent'], k)]['n'] += 1
                    rate[(r['agent'], k)]['P'] += p in pc and pc[p] in (None, c)
for k in sorted(rate):
    s = rate[k]
    print(f'{k[0]:8s} lane[{k[1]}] items holding a known point: n={s["n"]:4d} point rate {s["P"] / s["n"]:.3f}')
