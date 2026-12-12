# Lane[0] by step-limit band (proxy for v12/v8's Haiku plan: tasks whose field max step count is above 80).
import sys, collections, itertools
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/tools')
import core
for name in ('r50', 'r51'):
    runs = core.load(name); task, _ = core.prepare(runs)
    agree = collections.defaultdict(collections.Counter)
    pt = collections.defaultdict(collections.Counter)
    for t, info in task.items():
        if not info['several']:
            continue
        band = 'max steps >80 (Haiku plan predicted)' if max(r['steps'] or 0 for r in info['runs']) > 80 else 'max steps <=80 (Sonnet plan predicted)'
        wmap, _ = core.clusters(info)
        pc = core.point_cluster(info, wmap)
        lanes = {}
        for r in info['runs']:
            if r['agent'] not in ('train', 'sasu_v8'):
                continue
            if name == 'r51' and r['agent'] == 'train' and r['validator'].startswith('5E2L'):
                continue
            lanes[(r['agent'], r['validator'][:8])] = core.per_item(r, wmap)[0]
            for c, seq in lanes[(r['agent'], r['validator'][:8])].items():
                if c is None or not seq:
                    continue
                pt[(band, r['agent'])]['items'] += 1
                pt[(band, r['agent'])]['first is point'] += seq[0] in pc and (pc[seq[0]] in (None, c))
                pt[(band, r['agent'])]['item has point'] += any(pc[p] in (None, c) for p in pc)
        for a, b in itertools.combinations(lanes, 2):
            kind = 'cross' if a[0] != b[0] else 'same ' + a[0]
            for c in set(lanes[a]) & set(lanes[b]):
                if c is None or not lanes[a][c] or not lanes[b][c]:
                    continue
                agree[(band, kind)]['n'] += 1
                agree[(band, kind)]['same'] += lanes[a][c][0] == lanes[b][c][0]
    print('==', name)
    for k in sorted(agree):
        print(f'   {k[0]:40s} {k[1]:14s} items {agree[k]["n"]:4d} same lane[0] {agree[k]["same"] / max(1, agree[k]["n"]):5.1%}')
    for k in sorted(pt):
        s = pt[k]
        print(f'   {k[0]:40s} {k[1]:14s} items {s["items"]:4d} lane[0] is a point {s["first is point"] / max(1, s["items"]):5.1%} (items holding a known point {s["item has point"] / max(1, s["items"]):5.1%})')
