"""The shared-validator pairing's null: frozen (field agents keep all their runs while train and sasu_v8 keep one
validator's) against a like-for-like null (every agent restricted to the same validator). Races 51-52.
Usage: python3 -I -B shared_validator_null.py RAW [RAW ...]"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge/mirror_new/forks/fork_2/analysis/tools')
import collections, io, contextlib, statistics
import g1_race_measures as G
for raw in sys.argv[1:]:
    runs = G.load(raw)
    with contextlib.redirect_stdout(io.StringIO()):
        G.check_worlds(runs)
    G.annotate(runs)
    x, y = 'train', 'sasu_v8'
    shared = sorted({r['validator'] for r in runs if r['agent'] == x} & {r['validator'] for r in runs if r['agent'] == y})
    per_agent_v = collections.Counter((r['agent'], r['validator']) for r in runs)
    print(f'==== {raw.split("/")[-2]}: shared validators {shared}')
    for v in shared:
        for label, sub in (('frozen (field all runs)', [r for r in runs if r['agent'] not in (x, y) or r['validator'] == v]),
                           ('like-for-like (all on one validator)', [r for r in runs if r['validator'] == v])):
            by = collections.defaultdict(list)
            for r in sub:
                by[r['task']].append(r)
            ys = [r for r in sub if r['agent'] == y]
            qy = statistics.mean(r['nq'] for r in ys)
            null = []
            for a in sorted({r['agent'] for r in sub} - {x, y}):
                g = [r for r in sub if r['agent'] == a]
                if not g:
                    continue
                qa = statistics.mean(r['nq'] for r in g)
                if abs(qa - qy) / qy <= 0.03 and not any(r['pre_np'] for r in g):
                    null.append(G.lost_slots(by, a, y)[0])
            ls = G.lost_slots(by, x, y)[0]
            n_field = len({r['agent'] for r in sub} - {x, y})
            print(f'   {v} {label:38} train LS {ls:+d}; null {sorted(null)} (n={len(null)} of {n_field} field agents with runs); '
                  f'bar {max(null) if null else None}; median {statistics.median(null) if null else None}')
    print('   field runs per validator:', dict(collections.Counter(r['validator'] for r in runs if r['agent'] not in (x, y))))
