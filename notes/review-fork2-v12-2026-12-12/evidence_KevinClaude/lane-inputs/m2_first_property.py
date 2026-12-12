# (2) First property asked per item, train vs sasu_v8 on the same tasks; class of the first-asked property;
# rank of held-back points in each agent's observed per-item sequence. Races 50 and 51 (public feedback).
import sys, collections, itertools, json
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/tools')
import core

BAD = {'r51': {'train': {'5E2LP6En'}}}   # train's tao.bot run in race 51 (credit outage), reported apart


def runs_of(info, agent, name, include_bad=False):
    bad = BAD.get(name, {}).get(agent, set())
    return [r for r in info['runs'] if r['agent'] == agent and (include_bad or r['validator'][:8] not in bad)]


def is_point(p, c, pc):
    return p in pc and (pc[p] is None or pc[p] == c)


def main():
    out = {}
    for name in ('r50', 'r51'):
        runs = core.load(name)
        task, spread = core.prepare(runs)
        stats = collections.defaultdict(collections.Counter)
        ranks = collections.defaultdict(collections.Counter)
        firstcls = collections.defaultdict(collections.Counter)
        item_first = collections.defaultdict(collections.Counter)
        examples = collections.defaultdict(list)
        for t, info in sorted(task.items()):
            shape = 'several' if info['several'] else 'one'
            wmap, groups = core.clusters(info)
            pc = core.point_cluster(info, wmap)
            lanes = {}
            for ag in ('train', 'sasu_v8'):
                for r in runs_of(info, ag, name, include_bad=True):
                    lanes[(ag, r['validator'][:8])] = core.per_item(r, wmap)
            keys = list(lanes)
            # pairwise first-property agreement per item cluster
            for a, b in itertools.combinations(keys, 2):
                kind = 'x' if a[0] != b[0] else ('same:' + a[0])
                if any(k[1] in BAD.get(name, {}).get(k[0], set()) for k in (a, b)):
                    kind += ' (incl. outage run)'
                la, fa = lanes[a]
                lb, fb = lanes[b]
                for c in set(la) & set(lb):
                    if c is None or not la[c] or not lb[c]:
                        continue
                    stats[(shape, kind)]['items'] += 1
                    stats[(shape, kind)]['first same'] += la[c][0] == lb[c][0]
                    stats[(shape, kind)]['first in other top2'] += la[c][0] in lb[c][:2]
                    if kind == 'x' and la[c][0] != lb[c][0] and len(examples[shape]) < 400:
                        examples[shape].append((t, c, a, la[c][:4], b, lb[c][:4]))
                # which item asked first
                if la and lb:
                    ca = min(fa, key=fa.get); cb = min(fb, key=fb.get)
                    if ca is not None and cb is not None and shape == 'several':
                        item_first[kind]['pairs'] += 1
                        item_first[kind]['same first item'] += ca == cb
            # class of the first-asked property, rank of points
            for (ag, val), (lane, first) in lanes.items():
                tag = ag + (' (outage run)' if val in BAD.get(name, {}).get(ag, set()) else '')
                for c, seq in lane.items():
                    if c is None or not seq:
                        continue
                    pts_here = [p for p in info['held'] if pc[p] == c] + [p for p in info['held'] if pc[p] is None]
                    firstcls[(shape, tag)]['items'] += 1
                    if is_point(seq[0], c, pc):
                        firstcls[(shape, tag)]['first is a point'] += 1
                    elif pts_here:
                        firstcls[(shape, tag)]['first not a point, item holds a known point'] += 1
                    else:
                        firstcls[(shape, tag)]['first not a point, no known point on item'] += 1
                    firstcls[(shape, tag)]['props observed'] += len(seq)
                # ranks of known points (category known), by cluster
                for p, c in pc.items():
                    if c is None:
                        continue
                    seq = lane.get(c, [])
                    if p in seq:
                        k = seq.index(p)
                        ranks[(shape, tag)][str(min(k, 4)) if k < 4 else '4+'] += 1
                    else:
                        ranks[(shape, tag)]['never (observed depth %d)' % min(len(seq), 3)] += 1
        out[name] = {'stats': stats, 'firstcls': firstcls, 'ranks': ranks, 'item_first': item_first, 'examples': examples}
        print('=' * 20, name)
        print('A. First property per item cluster asked by both runs (pairs of runs on the same task)')
        for key in sorted(stats):
            s = stats[key]
            print(f'   {key[0]:8s} {key[1]:34s} items {s["items"]:4d}  same first {s["first same"] / max(1, s["items"]):5.1%}'
                  f'  first in other run\'s first two {s["first in other top2"] / max(1, s["items"]):5.1%}')
        print('B. Same first-asked item (several-item tasks, pairs of runs)')
        for k, s in sorted(item_first.items()):
            print(f'   {k:34s} pairs {s["pairs"]:4d}  same first item {s["same first item"] / max(1, s["pairs"]):5.1%}')
        print('C. Class of the first property asked per item cluster')
        for key in sorted(firstcls):
            s = firstcls[key]
            n = max(1, s['items'])
            print(f'   {key[0]:8s} {key[1]:22s} items {s["items"]:4d}  first is a point {s["first is a point"] / n:5.1%}'
                  f'  | not a point, item holds a point {s["first not a point, item holds a known point"] / n:5.1%}'
                  f'  | not a point, no point known {s["first not a point, no known point on item"] / n:5.1%}'
                  f'  | props observed per item {s["props observed"] / n:4.2f}')
        print('D. Rank of each known held-back (item, property) point in each run\'s observed sequence for that item')
        for key in sorted(ranks):
            s = ranks[key]
            n = sum(s.values())
            print(f'   {key[0]:8s} {key[1]:22s} points {n:4d}  ' + '  '.join(f'{k}: {v / n:4.0%}' for k, v in sorted(s.items())))
    import pickle
    pickle.dump({k: {kk: (dict(vv) if not isinstance(vv, dict) else {str(a): dict(b) if hasattr(b, 'items') else b for a, b in vv.items()}) for kk, vv in v.items()} for k, v in out.items()},
                open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/m2.pkl', 'wb'))


main()
