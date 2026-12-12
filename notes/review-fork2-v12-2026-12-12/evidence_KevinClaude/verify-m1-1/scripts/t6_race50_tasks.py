"""T6. Race 50 (and 49, 51): tasks with 2+ named questions. Per task: stacked questions overall and their pacing share
(excluding the 2+ named questions: leave-out persona evidence), agents drawing a pacing reply anywhere in the task,
and the 2+ named replies by agent. Shows whether the race share is a between-task mixture."""
import collections, sys, io, contextlib
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-1/scripts')
import base as B
with contextlib.redirect_stdout(io.StringIO()):
    import t4_personas as T4
for race in (49, 50, 51):
    runs, by, spread, vocab, held, shape, size = B.prepare(race)
    rows = B.two_named_rows(runs, held)
    keyset = {(id(x['run']), x['i']) for x in rows}
    print(f'== race {race}')
    tasks = sorted({x['run']['task'] for x in rows}, key=lambda t: shape[t])
    agg = collections.defaultdict(collections.Counter)
    for t in tasks:
        st_n = st_p = 0
        pac_agents = set()
        for r in by[t]:
            for i, ((msg, rep), (kind, _)) in enumerate(zip(r['pairs'], r['cls'])):
                k2 = T4.cls(kind, rep)
                if k2 == 'pacing':
                    pac_agents.add(r['agent'])
                if (id(r), i) in keyset:
                    continue
                if len(B.P.asked_properties(msg)) >= 2 or msg.count('?') >= 2:
                    st_n += 1
                    st_p += k2 == 'pacing'
        mine = [x for x in rows if x['run']['task'] == t]
        c = collections.Counter(T4.cls(x['k'], x['rep']) if x['k'] != 'revealed one' else 'revealed one' for x in mine)
        ag = collections.defaultdict(collections.Counter)
        for x in mine:
            ag[x['run']['agent']][T4.cls(x['k'], x['rep']) if x['k'] != 'revealed one' else 'revealed one'] += 1
        mixed_agents = sum(1 for a, cc in ag.items() if len(cc) > 1)
        persona = 'pacing' if st_p >= 3 else 'no pacing'
        agg[(shape[t], persona)].update(c)
        print(f'   {t} {shape[t]:7s} other stacked questions {st_n:4d}, pacing {st_p:3d} ({st_p / max(st_n, 1):4.0%}); agents with any pacing {len(pac_agents):2d}/{len({r["agent"] for r in by[t]})}'
              f' | 2+named from {len(ag):2d} agents ({mixed_agents} agents mixed): {B.dist(c)}')
    print('   -- grouped by leave-out persona (pacing if >= 3 pacing replies to the OTHER stacked questions):')
    for k in sorted(agg):
        print(f'      {k[0]:7s} {k[1]:9s} {B.dist(agg[k])}')
