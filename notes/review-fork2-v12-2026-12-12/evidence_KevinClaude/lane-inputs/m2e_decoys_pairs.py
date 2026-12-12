# First-asked property per item: point / decoy (the field's single questions on that property of that item get
# no-preference replies) / non-subject (they get confused replies) / unknown; task-level sign test of lane[0] point
# hits; the commonest disagreements.
import sys, collections, math
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/tools')
import core


def sign_p(a, b):
    n = a + b
    if n == 0:
        return 1.0
    k = min(a, b)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


for name in ('r50', 'r51'):
    runs = core.load(name); task, _ = core.prepare(runs)
    cls = collections.defaultdict(collections.Counter)
    tasks_cmp = collections.Counter()
    dis = collections.Counter()
    for t, info in task.items():
        shape = 'several' if info['several'] else 'one'
        wmap, _ = core.clusters(info, agents=None)
        pc = core.point_cluster(info, wmap)
        # field single-question replies by (cluster, property)
        single = collections.defaultdict(collections.Counter)
        for r in info['runs']:
            for i, props, iw, kind, heard in core.asked_sequence(r):
                if len(props) == 1:
                    c = core.cluster_of(iw, wmap) if info['several'] else 'ITEM'
                    single[(c, props[0])][kind] += 1
        hit = collections.defaultdict(list)
        firsts = collections.defaultdict(dict)
        for r in info['runs']:
            if r['agent'] not in ('train', 'sasu_v8'):
                continue
            if name == 'r51' and r['agent'] == 'train' and r['validator'].startswith('5E2L'):
                continue
            ln, first = core.per_item(r, wmap)
            for c, seq in ln.items():
                if c is None or not seq:
                    continue
                cc = c if info['several'] else 'ITEM'
                p = seq[0]
                if p in pc and (pc[p] in (None, c) or not info['several']):
                    k = 'point'
                else:
                    s = single.get((cc, p), collections.Counter())
                    n = sum(s.values())
                    if n == 0:
                        k = 'unknown (never asked alone)'
                    elif s['no preference'] >= s['confused'] and s['no preference'] > 0:
                        k = 'decoy (no preference)'
                    elif s['confused'] > 0:
                        k = 'non-subject (confused)'
                    else:
                        k = 'other'
                cls[(shape, r['agent'])][k] += 1
                hit[r['agent']].append(k == 'point')
                firsts[r['agent']].setdefault(c, collections.Counter())[p] += 1
        if hit['train'] and hit['sasu_v8']:
            a = sum(hit['train']) / len(hit['train']); b = sum(hit['sasu_v8']) / len(hit['sasu_v8'])
            tasks_cmp[(shape, 'train more' if a > b else ('sasu more' if b > a else 'equal'))] += 1
        for c in set(firsts['train']) & set(firsts['sasu_v8']):
            ta = firsts['train'][c].most_common(1)[0][0]; sa = firsts['sasu_v8'][c].most_common(1)[0][0]
            if ta != sa:
                dis[(shape, sa, ta)] += 1
    print('==', name)
    for key in sorted(cls):
        s = cls[key]; n = sum(s.values())
        print(f'   {key[0]:8s} {key[1]:8s} items {n:4d}  ' + '  '.join(f'{k} {v / n:4.0%}' for k, v in sorted(s.items())))
    for shape in ('one', 'several'):
        tm, sm, eq = tasks_cmp[(shape, 'train more')], tasks_cmp[(shape, 'sasu more')], tasks_cmp[(shape, 'equal')]
        print(f'   {shape:8s} tasks where lane[0] hits more points: train {tm}, sasu_v8 {sm}, equal {eq}; sign test p={sign_p(tm, sm):.2f}')
    print('   commonest lane[0] disagreements (shape, sasu_v8 first, train first):')
    for k, v in dis.most_common(12):
        print(f'      {v} {k}')
