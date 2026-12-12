# Lanes per run (train / sasu_v8), several-item tasks, own attribution; message counts; lane-depth observations.
import sys, pickle, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-6')
import li6_data as D
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-6'
AG = ('train', 'sasu_v8')


def item_clusters(info):
    """connected components of the item word sets asked by train / sasu_v8 in the task."""
    sets = []
    for r in info['runs']:
        if r['agent'] not in AG:
            continue
        for qs in r['qs']:
            for labels, item in qs:
                w = D.iwords(item)
                if w:
                    sets.append(set(w))
    comps = []
    for s in sets:
        hit = [c for c in comps if c & s]
        merged = set(s)
        for c in hit:
            merged |= c
            comps.remove(c)
        comps.append(merged)
    return [frozenset(c) for c in comps]


def cluster_of(iw, comps):
    best = [c for c in comps if c & iw]
    return max(best, key=lambda c: len(c & iw)) if best else None


def run_lanes(r, comps):
    """{cluster: [labels in first-asked order]}, [clusters in first-asked order], per-question records"""
    lanes = collections.OrderedDict()
    recs = []
    for i, qs in enumerate(r['qs']):
        for labels, item in qs:
            c = cluster_of(D.iwords(item), comps)
            if c is None:
                continue
            lane = lanes.setdefault(c, [])
            pos = []
            for p in labels:
                if p not in lane:
                    lane.append(p)
                pos.append(lane.index(p))
            recs.append((i, c, labels, pos))
    return lanes, list(lanes), recs


def held_clusters(info, comps):
    out = set()
    for p, groups in info['points'].items():
        for gw in groups:
            if gw:
                c = cluster_of(gw, comps)
                if c is not None:
                    out.add(c)
    return out


def mark(info, label, c):
    return 'P' if D.is_point(info['points'], label, c) else 'N'


if __name__ == '__main__':
    for name in ('r50', 'r51'):
        tasks = pickle.load(open(f'{W}/{name}_tasks.pkl', 'rb'))
        qm = collections.defaultdict(list)
        depth = collections.Counter()
        rate = collections.defaultdict(collections.Counter)
        sel = collections.defaultdict(collections.Counter)
        for t, info in tasks.items():
            if not info['several']:
                continue
            comps = item_clusters(info)
            held = held_clusters(info, comps)
            for r in info['runs']:
                if r['agent'] not in AG:
                    continue
                tag = r['agent'] + ('-outage' if (name == 'r51' and r['agent'] == 'train' and r['validator'].startswith('5E2L')) else '')
                qm[tag].append(sum(1 for qs in r['qs'] if qs))
                lanes, order, recs = run_lanes(r, comps)
                for c, lane in lanes.items():
                    for k, p in enumerate(lane[:4]):
                        depth[(tag, k)] += 1
                        if c in held:
                            rate[(tag, k)]['n'] += 1
                            rate[(tag, k)]['P'] += mark(info, p, c) == 'P'
                # selection: was lane[1] first asked in the same question as lane[0], or later?
                first_q = {}
                for i, c, labels, pos in recs:
                    for k in pos:
                        first_q.setdefault((c, k), (i, len(labels)))
                for c, lane in lanes.items():
                    if len(lane) > 1 and c in held:
                        same = first_q[(c, 1)][0] == first_q[(c, 0)][0]
                        l0p = mark(info, lane[0], c) == 'P'
                        sel[(tag, 'same' if same else 'later')]['n'] += 1
                        sel[(tag, 'same' if same else 'later')]['lane0 P'] += l0p
                        sel[(tag, 'same' if same else 'later')]['lane1 P'] += mark(info, lane[1], c) == 'P'
        print('==', name)
        for tag, v in sorted(qm.items()):
            print(f'   {tag:13s} question messages per several-item run: {collections.Counter(v).most_common()}  mean {sum(v) / len(v):.2f}')
        for (tag, k), n in sorted(depth.items()):
            rr = rate[(tag, k)]
            print(f'   {tag:13s} lane[{k}] observed on {n:4d} items; on items holding a known point n={rr["n"]:4d} point rate {rr["P"] / max(1, rr["n"]):.3f}')
        for key, s in sorted(sel.items()):
            print(f'   {key[0]:13s} lane[1] asked {key[1]:5s} than lane[0]: items {s["n"]:3d}  lane[0] a point {s["lane0 P"]:3d}  lane[1] a point {s["lane1 P"]:3d}')
