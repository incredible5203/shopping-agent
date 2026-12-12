"""T1. Reproduce race4x_two_points.out with my own driver, then split by task shape (several / one)."""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-1/scripts')
import base as B
for race in (49, 50, 51):
    runs, by, spread, vocab, held, shape, size = B.prepare(race)
    rows = B.two_named_rows(runs, held)
    one = collections.Counter()
    for r in runs:
        for (msg, rep), (kind, props) in zip(r['pairs'], r['cls']):
            named = [p for p in B.P.asked_properties(msg) if p in held[r['task']]]
            if len(named) == 1:
                one['revealed one' if kind == 'requirement' and props & set(named) else 'revealed another' if kind == 'requirement' else kind] += 1
    print(f'== race {race}')
    print('   one held-back named        ', B.dist(one))
    print('   two or more named (all)    ', B.dist(collections.Counter(x['k'] for x in rows)))
    for sh in ('several', 'one'):
        print(f'   two or more named, {sh:7s} ', B.dist(collections.Counter(x['k'] for x in rows if shape[x['run']['task']] == sh)))
    tasks2 = collections.Counter(shape[x['run']['task']] for x in rows)
    print('   distinct tasks with 2+ named questions:', {sh: len({x['run']['task'] for x in rows if shape[x['run']['task']] == sh}) for sh in ('several', 'one')})
