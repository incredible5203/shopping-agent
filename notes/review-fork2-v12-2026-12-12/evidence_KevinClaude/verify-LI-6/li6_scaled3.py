# Sensitivity: the field model over-predicts source-format 3-wide questions (calib_width.out: 37 actual vs 45.1
# expected, races 50-51, sasu_v8 + train). Scale 3-wide reveal probabilities by 37/45.1 and recompute C1's gain.
import sys, pickle, collections, random, zlib
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-6')
import li6_sim as SIM
import li6_main as MAIN
import li6_lanes as L
SCALE = 37 / 45.1
base = {m: SIM.outcome_table(m) for m in ('r50', 'r51')}


def scaled(model):
    d0 = base[model]

    def dist(pattern):
        out = d0(pattern)
        if len(pattern) < 3:
            return out
        o2 = []
        lost = 0.0
        for o, p in out:
            if isinstance(o, tuple):
                o2.append((o, p * SCALE)); lost += p * (1 - SCALE)
            elif o == 'nothing':
                o2.append((o, p))
            else:
                o2.append((o, p))
        o2 = [(o, p + lost) if o == 'nothing' else (o, p) for o, p in o2]
        if not any(o == 'nothing' for o, _ in o2):
            o2.append(('nothing', lost))
        return tuple(o2)
    return dist


W = MAIN.W
R = MAIN.pooled_rates()
for name, model in (('r51', 'r51'), ('r50', 'r50')):
    tasks = pickle.load(open(f'{W}/{name}_tasks.pkl', 'rb'))
    dist = scaled(model)
    acc = collections.defaultdict(list)
    for t, info in sorted(tasks.items()):
        if not info['several']:
            continue
        comps = L.item_clusters(info)
        held = L.held_clusters(info, comps)
        runs = [r for r in info['runs'] if r['agent'] in L.AG]
        M = max(sum(1 for qs in r['qs'] if qs) for r in runs)
        if M == 0:
            continue
        for r in runs:
            if name == 'r51' and r['agent'] == 'train' and r['validator'].startswith('5E2L'):
                continue
            lanes, order, recs = L.run_lanes(r, comps)
            order = order + [c for c in comps if c not in lanes]
            seed = zlib.crc32(f'{t}|{r["validator"]}|{r["agent"]}'.encode())
            for vname, rates, depth_obs, reps in (('U as N', None, None, 1), ('U source', R['sasu_v8'], None, 40), ('symmetric lane0', R['sasu_v8'], 1, 40)):
                tot = {'v12': 0.0, 'v8': 0.0}
                for rep in range(reps):
                    rng = random.Random(seed * 1000 + rep)
                    ln = []
                    for c in order:
                        obs = lanes.get(c, [])[:depth_obs] if depth_obs else lanes.get(c, [])
                        seq = [L.mark(info, p, c) for p in obs]
                        while len(seq) < MAIN.DEPTH:
                            k = len(seq)
                            seq.append('P' if (rates and c in held and rng.random() < rates[min(k, 3)]) else 'N')
                        ln.append(tuple(seq))
                    for s in tot:
                        tot[s] += SIM.simulate(tuple(ln), M, s, dist) / reps
                acc[(r['agent'], vname)].append(tot['v12'] - tot['v8'])
    print(f'{name} (reply model {model}, 3-wide reveals x{SCALE:.2f}): C1 gain per run')
    for k, v in sorted(acc.items()):
        print(f'   {k[0]:8s} {k[1]:16s} {sum(v) / len(v):+.3f}  (runs {len(v)})')
