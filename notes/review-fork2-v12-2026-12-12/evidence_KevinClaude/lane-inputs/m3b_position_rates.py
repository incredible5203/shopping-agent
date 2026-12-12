# Point rate by observed lane position, several-item tasks, per agent; and on items both agents observed at that depth.
import sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/tools')
import core
for name in ('r50', 'r51'):
    runs = core.load(name); task, _ = core.prepare(runs)
    rate = collections.defaultdict(collections.Counter)
    both = collections.defaultdict(collections.Counter)
    for t, info in task.items():
        if not info['several']:
            continue
        wmap, _ = core.clusters(info)
        pc = core.point_cluster(info, wmap)
        lanes = collections.defaultdict(list)
        for r in info['runs']:
            if r['agent'] not in ('train', 'sasu_v8'):
                continue
            if name == 'r51' and r['agent'] == 'train' and r['validator'].startswith('5E2L'):
                continue
            ln = core.per_item(r, wmap)[0]
            for c, seq in ln.items():
                if c is None:
                    continue
                lanes[(r['agent'], c)].append(seq)
                for k, p in enumerate(seq[:4]):
                    rate[(r['agent'], k)]['n'] += 1
                    rate[(r['agent'], k)]['P'] += p in pc and pc[p] in (None, c)
        for c in {c for (a, c) in lanes}:
            tr = lanes.get(('train', c), []); sa = lanes.get(('sasu_v8', c), [])
            for k in range(1, 4):
                trk = [s for s in tr if len(s) > k]; sak = [s for s in sa if len(s) > k]
                if trk and sak:
                    both[k]['items'] += 1
                    both[k]['train P'] += sum(s[k] in pc and pc[s[k]] in (None, c) for s in trk) / len(trk)
                    both[k]['sasu P'] += sum(s[k] in pc and pc[s[k]] in (None, c) for s in sak) / len(sak)
    print('==', name)
    for k in sorted(rate):
        s = rate[k]
        print(f'   {k[0]:8s} lane[{k[1]}] observed on {s["n"]:4d} items, point there {s["P"] / max(1, s["n"]):5.1%}')
    for k, s in sorted(both.items()):
        print(f'   both observed lane[{k}]: items {s["items"]:3d}  train point rate {s["train P"] / max(1, s["items"]):5.1%}  sasu {s["sasu P"] / max(1, s["items"]):5.1%}')
