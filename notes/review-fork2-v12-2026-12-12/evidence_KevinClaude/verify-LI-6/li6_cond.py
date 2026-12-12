# Like-for-like deep-lane comparison: P(lane[1] is a point | lane[0] is not a point), items holding a known point,
# per agent and race; and the unconditional lane[1] rate this implies with each agent's own lane[0] rate.
import sys, pickle, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-6')
import li6_lanes as L
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-6'
tot = collections.defaultdict(collections.Counter)
for name in ('r50', 'r51'):
    tasks = pickle.load(open(f'{W}/{name}_tasks.pkl', 'rb'))
    c = collections.defaultdict(collections.Counter)
    for t, info in tasks.items():
        if not info['several']:
            continue
        comps = L.item_clusters(info)
        held = L.held_clusters(info, comps)
        for r in info['runs']:
            if r['agent'] not in L.AG:
                continue
            tag = r['agent'] + ('-outage' if (name == 'r51' and r['agent'] == 'train' and r['validator'].startswith('5E2L')) else '')
            lanes, order, recs = L.run_lanes(r, comps)
            for cl, lane in lanes.items():
                if cl not in held:
                    continue
                m = [L.mark(info, p, cl) for p in lane]
                c[tag]['items'] += 1
                c[tag]['l0 P'] += m[0] == 'P'
                if len(m) > 1:
                    c[tag]['l1 obs'] += 1
                    key = 'after l0 P' if m[0] == 'P' else 'after l0 N'
                    c[tag][key + ' n'] += 1
                    c[tag][key + ' l1 P'] += m[1] == 'P'
                    if len(m) > 2:
                        c[tag][key + ' l2 obs'] += 1
                        c[tag][key + ' l1-2 P'] += ('P' in m[1:3])
    for tag, s in sorted(c.items()):
        a = s['after l0 N n']; b = s['after l0 P n']
        print(f"{name} {tag:13s} items {s['items']:4d}  lane0 P {s['l0 P'] / s['items']:.3f}  lane1 observed {s['l1 obs']:4d}:"
              f"  after lane0 N {s['after l0 N l1 P']:3d}/{a:3d} = {s['after l0 N l1 P'] / max(1, a):.3f}"
              f"  after lane0 P {s['after l0 P l1 P']:3d}/{b:3d} = {s['after l0 P l1 P'] / max(1, b):.3f}")
        agent = tag.split('-')[0]
        for k, v in s.items():
            tot[agent][k] += v
for agent, s in sorted(tot.items()):
    a = s['after l0 N n']
    p0 = s['l0 P'] / s['items']
    cond = s['after l0 N l1 P'] / max(1, a)
    print(f"pooled {agent:9s} lane0 P {p0:.3f}; lane1 P after lane0 N {s['after l0 N l1 P']}/{a} = {cond:.3f}; implied unconditional lane1 rate (ignoring lane0-P items) {cond * (1 - p0):.3f}")
