"""Independent: where the held-back subject sits in each agent's FIRST question about an item that holds one
(several-item tasks), and held-back properties heard per several-item run (my own held definition)."""
import collections, pickle, sys, re
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-size/work')
import indep as I
for race in (49, 50, 51):
    runs, gen, held = I.build(race, None)
    ev = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    shape = ev['shape']
    out = collections.defaultdict(collections.Counter)
    heard = collections.defaultdict(list)
    for r in runs:
        t = r['task']
        if shape.get(t, 0) <= 1 or not held.get(t):
            continue
        H = held[t]
        seen = set()
        got = set()
        for i, (m, rep) in enumerate(r['pairs']):
            k = I.key(rep)
            if k not in gen:
                for hit in I.OFTHE.finditer(rep):
                    prop = ' '.join(I.norm_prop(hit.group(1)).split()[-3:])
                    cat = frozenset(I.norm_words(hit.group(2)))
                    if (prop, cat) in set(H):
                        got.add((prop, cat))
            q = I.parse_question(m)
            if not q:
                continue
            props, item = q
            if not item:
                continue
            mine = [(hp, hc) for hp, hc in H if item & hc]
            if not mine:
                continue
            kk = frozenset(item)
            if kk in seen:
                continue
            seen.add(kk)
            flags = I.subject_flags(props, item, H)
            w = len(props)
            pos = 'pos1' if flags and flags[0] == 'S' else 'later' if 'S' in flags else 'not named'
            out[r['agent']][('w1' if w == 1 else 'w2' if w == 2 else 'w3+', pos)] += 1
        heard[r['agent']].append(len(got))
    print(f'== race {race}')
    for a in ('train', 'sasu_v8', 'Star', 'ORO8', 'Heron'):
        c = out.get(a)
        if not c:
            continue
        n = sum(c.values())
        p1 = sum(v for k, v in c.items() if k[1] == 'pos1') / n
        pl = sum(v for k, v in c.items() if k[1] == 'later') / n
        w2 = {k[1]: v for k, v in c.items() if k[0] == 'w2'}
        cond2 = w2.get('later', 0) / max(1, w2.get('later', 0) + w2.get('not named', 0))
        hn = heard[a]
        print(f'   {a:8s} first-q n={n:3d} subject first {p1:.0%} later {pl:.0%}  w2 cond2 {cond2:.2f}  widths {dict(sorted(c.items()))}')
        print(f'            held-back heard per several-item run {sum(hn)/len(hn):.2f} (runs {len(hn)})')
