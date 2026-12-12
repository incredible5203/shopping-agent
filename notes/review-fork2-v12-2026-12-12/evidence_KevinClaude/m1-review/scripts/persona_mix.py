"""Reply mixtures by task persona (no-subject pool: confused or nopref; pacing pool present or not), task shape and
question form. Persona = pools with >= 3 replies in the task (personas.py)."""
import collections, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/scripts')
import common as C
import stacked as ST

def persona_of(runs):
    per = collections.defaultdict(collections.Counter)
    for r in runs:
        for kind, _ in r['rc']:
            per[r['task']][kind] += 1
    out = {}
    for t, c in per.items():
        base = 'confused' if c['confused'] >= 3 and c['confused'] >= c['nopref'] else 'nopref'
        out[t] = (base, c['pacing'] >= 3)
    return out

def form(st, f):
    npts = st.count('point')
    held_other = sum(s in ('wrong', 'unmatched', 'noitem', 'point?') for s in st)
    if len(f) == 1:
        return 'single: point' if npts else ('single: held-back, other item' if held_other else 'single: no point')
    if npts >= 2:
        return 'stacked: 2+ points'
    if npts == 1:
        i = st.index('point')
        return 'stacked: 1 point, first' if i == 0 else 'stacked: 1 point, later'
    return 'stacked: no point' + (' (held-back of other item named)' if held_other else '')

if __name__ == '__main__':
    allrows = []
    for race in (49, 50, 51):
        runs, tasks = ST.prepare(race)
        pers = persona_of(runs)
        D = collections.defaultdict(collections.Counter)
        NT = collections.Counter()
        for t in tasks:
            NT[(tasks[t]['shape'],) + pers.get(t, ('nopref', False))] += 1
        for r in runs:
            task = tasks[r['task']]
            p = pers.get(r['task'], ('nopref', False))
            for asks, (kind, props) in zip(r['asks'], r['rc']):
                f = ST.flat(asks)
                if not f:
                    continue
                st = [ST.status(task, q, iw) for q, iw in f]
                rep, at = ST.reply_of(kind, props, f)
                if rep == 'answered':
                    pts = [i for i, s in enumerate(st) if s == 'point']
                    rep = ('first point answered' if pts and at == pts[0] else 'later point answered' if st[at] == 'point'
                           else f'answered {st[at]}')
                D[(task['shape'], p[0], 'pacing' if p[1] else 'no pacing', form(st, f))][rep] += 1
        print(f'===== race {race}; tasks by (shape, no-subject pool, pacing pool):', dict(sorted(NT.items())))
        for k in sorted(D):
            c = D[k]; n = sum(c.values())
            if n < 5:
                continue
            print(f'   {k[0]:7s} {k[1]:8s} {k[2]:9s} {k[3]:48s} n={n:5d}  ' + ', '.join(f'{a} {b / n:.0%}' for a, b in c.most_common(5)))
