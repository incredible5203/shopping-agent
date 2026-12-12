# Main recomputation for LI-6: v12 vs v8 schedule on train / sasu_v8 race lanes, own attribution and simulator.
import sys, pickle, collections, random, zlib
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-6')
import li6_data as D
import li6_lanes as L
import li6_sim as SIM
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-6'
DEPTH = 6
REPS = int(sys.argv[2]) if len(sys.argv) > 2 else 60


def pooled_rates():
    rate = collections.defaultdict(collections.Counter)
    for name in ('r50', 'r51'):
        tasks = pickle.load(open(f'{W}/{name}_tasks.pkl', 'rb'))
        for t, info in tasks.items():
            if not info['several']:
                continue
            comps = L.item_clusters(info)
            held = L.held_clusters(info, comps)
            for r in info['runs']:
                if r['agent'] not in L.AG or (name == 'r51' and r['agent'] == 'train' and r['validator'].startswith('5E2L')):
                    continue
                lanes, order, recs = L.run_lanes(r, comps)
                for c, lane in lanes.items():
                    if c not in held:
                        continue
                    for k, p in enumerate(lane[:4]):
                        rate[(r['agent'], k)]['n'] += 1
                        rate[(r['agent'], k)]['P'] += L.mark(info, p, c) == 'P'
    return {a: {k: rate[(a, k)]['P'] / max(1, rate[(a, k)]['n']) for k in range(4)} for a in L.AG}


def main(name):
    tasks = pickle.load(open(f'{W}/{name}_tasks.pkl', 'rb'))
    dist = SIM.outcome_table(sys.argv[3] if len(sys.argv) > 3 else "r51")
    R = pooled_rates()
    print('pooled point rates on items holding a known point (r50+r51):', {a: {k: round(v, 3) for k, v in d.items()} for a, d in R.items()})
    res = collections.defaultdict(dict)   # (tag, variant, schedule) -> {task: [values]}
    meta = collections.Counter()
    for t, info in sorted(tasks.items()):
        if not info['several']:
            continue
        comps = L.item_clusters(info)
        held = L.held_clusters(info, comps)
        runs = [r for r in info['runs'] if r['agent'] in L.AG]
        qn = {id(r): sum(1 for qs in r['qs'] if qs) for r in runs}
        M = max(qn.values()) if qn else 0
        if M == 0:
            continue
        meta['tasks'] += 1
        meta[('n clusters', len(comps))] += 1
        for r in runs:
            tag = r['agent'] + ('-outage' if (name == 'r51' and r['agent'] == 'train' and r['validator'].startswith('5E2L')) else '')
            lanes, order, recs = L.run_lanes(r, comps)
            order = order + [c for c in comps if c not in lanes]
            seed = zlib.crc32(f'{t}|{r["validator"]}|{r["agent"]}'.encode())

            def build(depth_obs, fill):
                out = []
                for c in order:
                    obs = lanes.get(c, [])[:depth_obs] if depth_obs is not None else lanes.get(c, [])
                    seq = [L.mark(info, p, c) for p in obs]
                    while len(seq) < DEPTH:
                        seq.append(fill(len(seq), c))
                    out.append(tuple(seq))
                return tuple(out)

            def add(variant, lanes_fn, reps, Ms):
                for sched, kw in (('v12', {}), ('v8', {}), ('v8 no lead/skip', {'lead': False, 'follow_skip': False})):
                    vals = []
                    for rep in range(reps):
                        ln = lanes_fn(rep)
                        vals.append(SIM.simulate(ln, Ms, 'v8' if sched.startswith('v8') else 'v12', dist, **kw))
                    res[(tag, variant, sched)].setdefault(t, []).append(sum(vals) / len(vals))
            add('U as N', lambda rep: build(None, lambda k, c: 'N'), 1, M)
            add('U as N, own M', lambda rep: build(None, lambda k, c: 'N'), 1, qn[id(r)])
            for vname, rates, depth_obs in (('U source', R['sasu_v8'], None), ('U own', R['train' if r['agent'] == 'train' else 'sasu_v8'], None),
                                            ('symmetric lane0', R['sasu_v8'], 1), ('U half source', {k: v / 2 for k, v in R['sasu_v8'].items()}, None)):
                def lanes_fn(rep, rates=rates, depth_obs=depth_obs, vname=vname):
                    rng = random.Random(seed * 1000 + rep + zlib.crc32(vname.encode()))
                    return build(depth_obs, lambda k, c: 'P' if (c in held and rng.random() < rates[min(k, 3)]) else 'N')
                add(vname, lanes_fn, REPS, M)
            # actual heard points and expected from the run's own questions
            told = set(); exp = 0.0; named_act = set()
            for (m, reply), (kind, heard), qs in zip(r['pairs'], r['cls'], r['qs']):
                for labels, item in qs:
                    c = L.cluster_of(D.iwords(item), comps)
                    pat = ''.join('P' if (c is not None and L.mark(info, p, c) == 'P' and (p, c) not in told) else 'N' for p in labels)
                    exp += sum(pr for o, pr in dist(pat) if isinstance(o, tuple))
                    for p in labels:
                        if p in heard and p in info['points']:
                            told.add((p, c)); named_act.add(p)
            act = {p for kind, heard in r['cls'] if kind == 'requirement' for p in heard if p in info['points']}
            res[(tag, 'calib', 'expected from own questions')].setdefault(t, []).append(exp)
            res[(tag, 'calib', 'actual named in question')].setdefault(t, []).append(len(named_act))
            res[(tag, 'calib', 'actual heard')].setdefault(t, []).append(len(act))
    pickle.dump({k: v for k, v in res.items()}, open(f'{W}/main_{name}_' + (sys.argv[3] if len(sys.argv) > 3 else 'r51') + '.pkl', 'wb'))
    print(name, dict(meta))
    common = set.intersection(*[set(v) for v in res.values()])
    print(f'{name}: several-item tasks in common {len(common)}')
    for key in sorted(res):
        vals = [sum(v) / len(v) for tt, v in res[key].items() if tt in common]
        print(f'   {key[0]:13s} {key[1]:16s} {key[2]:28s} per run {sum(vals) / len(vals):.3f}   total {sum(vals):6.2f}')


if __name__ == '__main__':
    main(sys.argv[1])
