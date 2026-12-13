"""Frozen E-1..E-3 per agent per race, with flagged train/sasu_v8 runs listed."""
import sys, collections, io, contextlib
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/scripts')
import g1load as L
G = L.G
for race in (50, 51, 52):
    runs = L.load(race)
    with contextlib.redirect_stdout(io.StringIO()):
        by = G.annotate(runs)
    per = collections.defaultdict(lambda: [0, 0, 0, 0])
    flagged = []
    for r in runs:
        e = G.endgame(r)
        p = per[r['agent']]
        for k in range(3): p[k] += e[k]
        p[3] += 1
        if r['agent'] in ('train', 'sasu_v8') and any(e):
            flagged.append((r['agent'], r['task'], r['validator'], r['world'][:8], e, r['term'], r['category'], r['steps'], r['limit'],
                            r['ends'][0][:4] if r['ends'] else None))
    print(f'== race {race}')
    for a, p in sorted(per.items(), key=lambda x: x[0].lower()):
        print(f'   {a:24s} E-1 {p[0]} E-2 {p[1]} E-3 {p[2]} of {p[3]}')
    field = [p for a, p in per.items() if a not in ('train', 'sasu_v8')]
    for k, nm in enumerate(('E-1', 'E-2', 'E-3')):
        v = sorted(p[k] for p in field)
        print(f'   field {nm}: per-agent {v} total {sum(v)} of {sum(p[3] for p in field)}')
    for f in flagged: print('   flagged', f)
