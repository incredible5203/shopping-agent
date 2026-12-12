"""two_points.py's test (questions naming two or more held-back properties, property-level, via the repo's
asked_properties) split by task shape and task persona, with the curated pools. Reproduces the repo's totals first."""
import collections, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/scripts')
import common as C
import persona_mix as PM
import stacked as ST
P = C.P
for race in (49, 50, 51):
    runs, tasks = ST.prepare(race)
    pers = PM.persona_of(runs)
    out = collections.defaultdict(collections.Counter)
    for r in runs:
        task = tasks[r['task']]
        p = pers.get(r['task'], ('nopref', False))
        for (message, reply), (kind, props) in zip(r['pairs'], r['rc']):
            named = [q for q in P.asked_properties(message) if q in task['held']]
            if len(named) < 2:
                continue
            k = ('revealed one of them' if kind == 'requirement' and props & set(named) else
                 'revealed another' if kind == 'requirement' else kind)
            out[('all shapes', 'all')][k] += 1
            out[(task['shape'], 'all')][k] += 1
            out[(task['shape'], f"{p[0]}, {'pacing' if p[1] else 'no pacing'}")][k] += 1
    print(f'== race {race}: questions naming two or more held-back properties (property level)')
    for k in sorted(out):
        c = out[k]; n = sum(c.values())
        print(f'   {k[0]:10s} {k[1]:22s} n={n:4d}  ' + ', '.join(f'{a} {b / n:.0%}' for a, b in c.most_common(5)))
