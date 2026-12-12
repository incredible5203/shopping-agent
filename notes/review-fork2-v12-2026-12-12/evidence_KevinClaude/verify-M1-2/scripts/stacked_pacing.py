import sys, collections, statistics
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-2/scripts')
import lib
for race in (49, 50, 51):
    runs = lib.load(race)
    gen, fam, cnt, tasks = lib.pools(runs)
    shape, nitems, by = lib.shapes(runs)
    famof = {t: g[0]['family'] for t, g in by.items()}
    pacing_fams = {fam[k] for k, v in gen.items() if v == 'pacing'}
    per = collections.defaultdict(collections.Counter)
    for r in runs:
        for _, m, rep in r['pairs']:
            per[r['task']][lib.rclass(rep, gen)] += 1
    ptask = {t: per[t]['pacing'] >= 3 for t in by}
    D = collections.defaultdict(collections.Counter)
    W = collections.defaultdict(collections.Counter)
    nmsg = collections.Counter()
    for r in runs:
        t = r['task']
        for _, m, rep in r['pairs']:
            if not m: continue
            w = lib.width(m)
            nmsg['all'] += 1
            if w == 0:
                nmsg['unparsed'] += 1
                key = 'unparsed'
            else:
                key = 'stacked' if w >= 2 else 'single'
            c = lib.rclass(rep, gen)
            D[(shape[t], 'pacing task' if ptask[t] else 'no pacing task', key)][c] += 1
            W[(famof[t] in pacing_fams, shape[t], min(w, 5))][c] += 1
    print(f'===== race {race}  messages {nmsg["all"]}, unparsed {nmsg["unparsed"]} ({nmsg["unparsed"]/nmsg["all"]:.0%})')
    for k in sorted(D):
        c = D[k]; n = sum(c.values())
        print(f'   {k[0]:8s} {k[1]:15s} {k[2]:9s} n={n:5d}  pacing {c["pacing"]/n:5.1%} ({c["pacing"]})  confused {c["confused"]/n:4.0%}  nopref {c["nopref"]/n:4.0%}  specific {c["specific"]/n:4.0%}  ack {c["ack"]/n:4.0%}')
    print('   -- by world type, shape, width (5=5+): pacing share')
    for k in sorted(W):
        c = W[k]; n = sum(c.values())
        print(f'      pacing-world={k[0]!s:5s} {k[1]:8s} width {k[2]} n={n:5d} pacing {c["pacing"]/n:5.1%}  confused {c["confused"]/n:4.0%} nopref {c["nopref"]/n:4.0%} specific {c["specific"]/n:4.0%}')
