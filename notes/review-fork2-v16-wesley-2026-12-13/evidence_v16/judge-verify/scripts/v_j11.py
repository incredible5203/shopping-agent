"""J11: no-sasu_v8 fallback: every agent with >=150 runs as control (frozen measure), sasu_v8 removed; summarise."""
import sys, collections, io, contextlib, statistics
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/scripts')
import g1load as L
G = L.G
for race in (50, 51, 52):
    runs = [r for r in L.load(race) if r['agent'] != 'sasu_v8']
    with contextlib.redirect_stdout(io.StringIO()):
        by = G.annotate(runs)
        agents = collections.Counter(r['agent'] for r in runs)
        res = []
        for c in sorted(a for a, n in agents.items() if n >= 150 and a != 'train'):
            res.append((c, G.measure(by, runs, 'train', c, f'control {c}')))
    rows = []
    for c, o in res:
        rows.append((c, o['ls'], o['ls_bar'], len(o['ls_null']), o['g13']))
    withbar = [r for r in rows if r[2] is not None]
    passes = sum(1 for r in withbar if r[1] <= r[2])
    med_ls = statistics.median(r[1] for r in rows); med_bar = statistics.median(r[2] for r in withbar) if withbar else None
    med_diff = statistics.median(r[1] - r[2] for r in withbar) if withbar else None
    print(f'== race {race}: controls {len(rows)}, with a null {len(withbar)}; LS<=bar in {passes}/{len(withbar)}; median LS {med_ls}, median bar {med_bar}, median(LS-bar) {med_diff}')
    for r in rows: print('   ', r)
