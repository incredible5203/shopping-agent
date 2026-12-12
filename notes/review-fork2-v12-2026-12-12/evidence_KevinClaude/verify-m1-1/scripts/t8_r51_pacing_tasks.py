"""T8. Race 51's several-item pacing-persona tasks: per task, stacked questions, pacing share, agents drawing pacing,
properties heard (>= 1 run), field pass rate. And the race-level pacing-persona shares by shape for all three races."""
import collections, sys, io, contextlib
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-1/scripts')
import base as B
with contextlib.redirect_stdout(io.StringIO()):
    import t4_personas as T4
for race in (49, 50, 51):
    runs, by, spread, vocab, held, shape, size = B.prepare(race)
    pac = collections.Counter(); st = collections.Counter(); stp = collections.Counter(); ag = collections.defaultdict(set)
    heard1 = collections.defaultdict(set)
    for r in runs:
        for (msg, rep), (kind, props) in zip(r['pairs'], r['cls']):
            k2 = T4.cls(kind, rep)
            if kind == 'requirement':
                heard1[r['task']] |= props
            if k2 == 'pacing':
                pac[r['task']] += 1; ag[r['task']].add(r['agent'])
            if len(B.P.asked_properties(msg)) >= 2 or msg.count('?') >= 2:
                st[r['task']] += 1; stp[r['task']] += k2 == 'pacing'
    nag = len({r['agent'] for r in runs})
    share = collections.Counter((shape[t], pac[t] >= 3) for t in by)
    print(f'== race {race}: pacing-persona tasks: several {share[("several", True)]}/{share[("several", True)] + share[("several", False)]}, '
          f'one {share[("one", True)]}/{share[("one", True)] + share[("one", False)]}')
    if race == 51:
        for t in sorted(by, key=lambda t: -stp[t]):
            if shape[t] == 'several' and pac[t] >= 3:
                pr = sum(r['passed'] for r in by[t]) / len(by[t])
                print(f'   {t} items {size[t]} stacked {st[t]:3d} pacing {stp[t]:3d} ({stp[t] / max(st[t], 1):4.0%}) agents with pacing {len(ag[t]):2d}/{nag}'
                      f'  heard(>=1 run) {len(heard1[t])} held(>=2) {len(held[t])}  field pass {pr:4.0%}')
