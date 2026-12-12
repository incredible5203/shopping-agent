"""T7. Can race 51's pacing-persona tasks show 2+ subject questions at all? Held-back threshold relaxed to 'heard in >= 1
run'; questions naming 2+ such properties (first clause, or across all '?' clauses), by persona and shape."""
import collections, re, sys, io, contextlib
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-1/scripts')
import base as B
with contextlib.redirect_stdout(io.StringIO()):
    import t4_personas as T4

def all_clauses(msg):
    out = []
    for part in str(msg).split('?'):
        out += [p for p in B.P.asked_properties(part + '?')] if part.strip() else []
    return out

for race in (49, 50, 51):
    runs, by, spread, vocab, held, shape, size = B.prepare(race)
    heard1 = collections.defaultdict(set)
    for r in runs:
        for kind, props in r['cls']:
            if kind == 'requirement':
                heard1[r['task']] |= props
    pac = collections.Counter()
    for r in runs:
        pac[r['task']] += sum(T4.cls(k, rep) == 'pacing' for (k, _), (_, rep) in zip(r['cls'], r['pairs']))
    persona = {t: pac[t] >= 3 for t in by}
    D = collections.defaultdict(collections.Counter)
    T = collections.defaultdict(set)
    for r in runs:
        t = r['task']
        for (msg, rep), (kind, props) in zip(r['pairs'], r['cls']):
            for mode, names in (('first clause, held>=2 runs', [p for p in B.P.asked_properties(msg) if p in held[t]]),
                                ('first clause, heard>=1 run', [p for p in B.P.asked_properties(msg) if p in heard1[t]]),
                                ('all clauses, held>=2 runs', [p for p in all_clauses(msg) if p in held[t]])):
                if len(set(names)) < 2:
                    continue
                k = ('revealed one' if kind == 'requirement' and props & set(names) else
                     'requirement (other)' if kind == 'requirement' else T4.cls(kind, rep))
                D[(mode, shape[t], persona[t])][k] += 1
                T[(mode, shape[t], persona[t])].add(t)
    print(f'== race {race}')
    for k in sorted(D):
        print(f'   {k[0]:27s} {k[1]:7s} {"pacing" if k[2] else "no pacing":9s} tasks {len(T[k]):2d}  {B.dist(D[k])}')
