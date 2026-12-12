# (3) v12's restored schedule (the source's: two properties per question, three in the last, one after a pacing reply
# with the first unused label re-asked alone) run on each agent's race-51 several-item lane orders, with the race-51
# several-item reply behaviour measured from the whole field (m3_reply_model.py). Exact expectation over reply outcomes.
# Lanes are the per-item sequences each run actually asked (deduplicated); positions a run never reached are 'U'.
import sys, collections, pickle, functools
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/tools')
import core
RM = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/reply_model.pkl', 'rb'))


def dist(name, pattern):
    """Outcome distribution {('reveal', k) | 'pacing' | 'nothing': p} for a pattern of P/N labels."""
    tab = RM[(name, True)]
    key = pattern[:3] + ('+' if len(pattern) > 3 else '')
    s = tab.get(key)
    if not s or sum(s.values()) < 15:
        # back off: keep the first P only
        k = pattern.find('P')
        key2 = ''.join('P' if i == k else 'N' for i in range(len(pattern)))[:3] + ('+' if len(pattern) > 3 else '')
        s = tab.get(key2)
        if not s or sum(s.values()) < 15:
            s = tab.get(key2[:3]) or tab.get('N')
    n = sum(s.values())
    out = collections.Counter()
    for o, v in s.items():
        if o.startswith('reveal@'):
            k = int(o[7:])
            if k < len(pattern) and pattern[k] == 'P':
                out[('reveal', k)] += v / n
            else:
                out['nothing'] += v / n
        elif o == 'pacing':
            out['pacing'] += v / n
        else:
            out['nothing'] += v / n
    return out


def simulate(name, lanes, order, M, schedule='v12', fill=None):
    """lanes: {item: [labels with 'P'/'N'/'U' marks as (prop, mark)]}; returns expected points revealed."""
    items = list(order)

    def mark(label):
        return label[1]

    @functools.lru_cache(maxsize=None)
    def go(msgs_left, used, told, found, spent, mode, follow):
        if msgs_left <= 0:
            return 0.0
        usedd = dict(used); toldd = dict(told); foundd = dict(found); spentd = dict(spent)
        live = {}
        for it in items:
            left = [lb for lb in lanes[it] if lb[0] not in usedd.get(it, ()) and lb[0] not in toldd.get(it, ())]
            if left:
                live[it] = left
        if follow:
            it, labels = follow[0], (follow[1],)
            labels = [lb for lb in lanes[it] if lb[0] == labels[0]]
            follow = None
        else:
            if not live:
                return 0.0
            if schedule == 'v12':
                it = sorted(live, key=lambda n: (foundd.get(n, 0) > 0, spentd.get(n, 0), items.index(n)))[0]
                width = (3 if msgs_left <= 1 else 2) if mode == 'lists' else 1
            else:   # v8: P-D (one property while uncovered items need the remaining messages), A' leads
                uncovered = [n for n in live if spentd.get(n, 0) == 0]
                short = bool(uncovered) and msgs_left <= len(uncovered) + 1
                it = sorted(live, key=lambda n: (foundd.get(n, 0) > 0, spentd.get(n, 0), items.index(n)))[0]
                uncovered2 = [n for n in live if spentd.get(n, 0) == 0]
                width = 1 if (len(items) > 1 and short) else ((3 if msgs_left <= 1 else 2) if mode == 'lists' else 1)
            labels = live[it][:width]
        pattern = ''.join('P' if mark(lb) == 'P' else 'N' for lb in labels)
        ev = 0.0
        spent2 = dict(spentd); spent2[it] = spent2.get(it, 0) + 1
        for outcome, p in dist(name, pattern).items():
            if p <= 0:
                continue
            used2 = {k: set(v) for k, v in usedd.items()}; told2 = {k: set(v) for k, v in toldd.items()}; found2 = dict(foundd)
            gain = 0.0
            mode2 = mode
            follow2 = None
            if isinstance(outcome, tuple):
                k = outcome[1]
                told2.setdefault(it, set()).add(labels[k][0])
                found2[it] = found2.get(it, 0) + 1
                gain = 1.0
                crowded = False
            else:
                crowded = outcome == 'pacing'
            new = isinstance(outcome, tuple)
            u = used2.setdefault(it, set())
            if len(labels) == 1:
                u.add(labels[0][0])
                if crowded:
                    mode2 = 'single'
            elif crowded and not new:
                mode2 = 'single'
                first = next((lb for lb in labels if lb[0] not in u), None)
                if first is not None:
                    follow2 = (it, first[0])
            elif not crowded and len(labels) <= 3:
                u.update(lb[0] for lb in labels)
            else:
                k = outcome[1] if new else -1
                u.update(lb[0] for lb in labels[:max(k, 0) + 1])
            key = lambda d: tuple(sorted((a, tuple(sorted(b))) for a, b in d.items()))
            ev += p * (gain + go(msgs_left - 1, key(used2), key(told2), tuple(sorted(found2.items())), tuple(sorted(spent2.items())), mode2, follow2))
        return ev
    return go(M, (), (), (), (), 'lists', None)


def lanes_for(r, info, wmap, pc, depth, fill_mark, all_items=()):
    ln, first = core.per_item(r, wmap)
    lanes, order = {}, []
    for c in sorted((c for c in ln if c is not None), key=lambda c: first[c]):
        seq = [(p, 'P' if (p in pc and pc[p] in (None, c)) else 'N') for p in ln[c]]
        while len(seq) < depth:
            seq.append((f'?{len(seq)}', fill_mark(len(seq), c)))
        lanes[c] = tuple(seq)
        order.append(c)
    for c in all_items:   # items of the task this run never asked: unknown lanes, after its own
        if c not in lanes:
            lanes[c] = tuple((f'?{k}', fill_mark(k, c)) for k in range(depth))
            order.append(c)
    return lanes, order


RATES = {'train': {0: 0.376, 1: 0.265, 2: 0.125, 3: 0.156}, 'sasu_v8': {0: 0.350, 1: 0.202, 2: 0.195, 3: 0.048}}   # m3e_conditional_rates.out: items holding a known point, races 50+51


def main():
    import random
    name = sys.argv[1] if len(sys.argv) > 1 else 'r51'
    runs = core.load(name); task, _ = core.prepare(runs)
    res = collections.defaultdict(lambda: collections.defaultdict(list))
    for t, info in sorted(task.items()):
        if not info['several']:
            continue
        wmap, _ = core.clusters(info)
        pc = core.point_cluster(info, wmap)
        qmsgs = [sum(1 for (m, _) in r['pairs'] if core.questions(m)) for r in info['runs'] if r['agent'] in ('train', 'sasu_v8')]
        M = max(qmsgs) if qmsgs else 0
        if M == 0:
            continue
        all_items = sorted({c for r in info['runs'] if r['agent'] in ('train', 'sasu_v8') for c in core.per_item(r, wmap)[0] if c is not None})
        held_items = {c for c in pc.values() if c is not None}
        for r in info['runs']:
            if r['agent'] not in ('train', 'sasu_v8'):
                continue
            tag = r['agent'] + ('-outage' if r['agent'] == 'train' and r['validator'].startswith('5E2L') else '')
            lanes, order = lanes_for(r, info, wmap, pc, 4, lambda k, c: 'N', all_items)
            if not order:
                continue
            for sched in ('v12', 'v8'):
                res[(tag, 'U as N', sched)][t].append(simulate(name, lanes, order, M, sched))
            for fill_name, rates in (('U own', RATES[r['agent']]), ('U source', RATES['sasu_v8'])):
                rng = random.Random(hash((t, r['validator'], fill_name)) & 0xffffffff)
                evs = collections.defaultdict(list)
                for rep in range(40):
                    draw = {}
                    def fm(k, c, rates=rates, rng=rng, draw=draw):
                        key = (k, c)
                        if key not in draw:
                            # a point only on an item that holds a known point (or any item when none is known)
                            ok = (c in held_items) or not held_items
                            draw[key] = 'P' if (ok and rng.random() < rates.get(k, rates[3]) * (len(held_items) and 1)) else 'N'
                        return draw[key]
                    lanes, order = lanes_for(r, info, wmap, pc, 4, fm, all_items)
                    for sched in ('v12', 'v8'):
                        evs[sched].append(simulate(name, lanes, order, M, sched))
                for sched, v in evs.items():
                    res[(tag, fill_name, sched)][t].append(sum(v) / len(v))
            heard = 0
            for c in set(pc.values()):
                pass
            actual = len({p for p in r['heard'] if p in pc})
            res[(tag, 'actual', '')][t].append(actual)
    print('Race 51 several-item tasks: expected held-back points revealed per run (mean over tasks of the mean over runs)')
    tasks_common = None
    for key, per in res.items():
        tasks_common = set(per) if tasks_common is None else tasks_common & set(per)
    for key in sorted(res):
        per = res[key]
        vals = [sum(v) / len(v) for t, v in per.items() if t in tasks_common]
        print(f'   {key[0]:14s} {key[1]:8s} {key[2]:4s} tasks {len(vals):3d}  per run {sum(vals) / len(vals):.3f}  total over tasks {sum(vals):6.2f}')
    pickle.dump({k: dict(v) for k, v in res.items()}, open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/m3_sim.pkl', 'wb'))


if __name__ == '__main__':
    main()
