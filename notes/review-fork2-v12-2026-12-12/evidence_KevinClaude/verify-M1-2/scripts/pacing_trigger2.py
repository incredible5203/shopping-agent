"""In pacing worlds: pacing share of questions by width and by number of held-back properties named.
Also: questions naming 2+ held-back properties, reply class by world type (the plan's 'two or more subjects' case)."""
import sys, collections, re, statistics
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-2/scripts')
import lib
from width_persona import asked, heard_props
for race in (49, 50, 51):
    runs = lib.load(race)
    gen, fam, cnt, tasks = lib.pools(runs)
    shape, nitems, by = lib.shapes(runs)
    famof = {t: g[0]['family'] for t, g in by.items()}
    pacing_fams = {fam[k] for k, v in gen.items() if v == 'pacing'}
    D = collections.defaultdict(collections.Counter)
    TWO = collections.defaultdict(collections.Counter)
    for t, g in by.items():
        vocab = {p for r in g for _, m, rep in r['pairs'] if m for p in asked(m) if 2 < len(p) < 40}
        c = collections.Counter()
        for r in g:
            h = set()
            for _, m, rep in r['pairs']:
                if lib.rclass(rep, gen) == 'specific':
                    h |= heard_props(rep, vocab)
            c.update(h)
        held = {p for p, n in c.items() if n >= 2}
        pw = famof[t] in pacing_fams
        for r in g:
            for _, m, rep in r['pairs']:
                if not m: continue
                a = asked(m)
                if not a: continue
                w = len(a)
                nh = len(set(a) & held)
                cl = lib.rclass(rep, gen)
                if pw:
                    D[(shape[t], 'w1' if w == 1 else 'w2' if w == 2 else 'w3-4' if w <= 4 else 'w5+', min(nh, 2))][cl] += 1
                if nh >= 2:
                    TWO[('pacing world' if pw else 'non-pacing world')][cl] += 1
    print(f'== race {race} (pacing worlds): pacing share by shape, width, held-back named (0/1/2+)')
    for k in sorted(D):
        c = D[k]; n = sum(c.values())
        if n < 15: continue
        print(f'   {k[0]:8s} {k[1]:5s} held-named {k[2]}  n={n:5d} pacing {c["pacing"]/n:4.0%} specific {c["specific"]/n:4.0%} confused {c["confused"]/n:4.0%} nopref {c["nopref"]/n:4.0%}')
    for k, c in TWO.items():
        n = sum(c.values())
        print(f'   questions naming 2+ held-back properties, {k:16s} n={n:4d}: ' + ', '.join(f'{a} {b/n:.0%}' for a, b in c.most_common()))
