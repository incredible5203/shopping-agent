# Exact (one-decimal) values behind LI-3's rounded m2e/m3e numbers, using lane-inputs core (re-implemented counting).
import sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/tools')
import core
for name in ('r50', 'r51'):
    runs = core.load(name); task, _ = core.prepare(runs)
    cnt = collections.defaultdict(collections.Counter)
    for t, info in task.items():
        shape = 'several' if info['several'] else 'one'
        wmap, _ = core.clusters(info, agents=None)
        pc = core.point_cluster(info, wmap)
        for r in info['runs']:
            if r['agent'] not in ('train', 'sasu_v8'):
                continue
            if name == 'r51' and r['agent'] == 'train' and r['validator'].startswith('5E2L'):
                continue
            ln, first = core.per_item(r, wmap)
            for c, seq in ln.items():
                if c is None or not seq:
                    continue
                p = seq[0]
                ok = p in pc and (pc[p] in (None, c) or not info['several'])
                cnt[(shape, r['agent'])]['n'] += 1
                cnt[(shape, r['agent'])]['pt'] += ok
                # split: point with known category on this item vs unknown-category point
                if ok:
                    cnt[(shape, r['agent'])]['pt_unknown_cat'] += (pc[p] is None)
    for k in sorted(cnt):
        s = cnt[k]
        print(name, k, 'items', s['n'], 'lane0 point', s['pt'], f"{s['pt']/s['n']:.1%}", 'of which category unknown', s['pt_unknown_cat'])
