"""T3. The reply texts behind 'generic other' / 'no preference' / 'pacing' in the 2+ named questions (several-item), and
the race-50 one-item non-pacing replies inside pacing tasks; to check the reviewer's re-classing of race 49's
'generic other' as confused."""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-1/scripts')
import base as B
for race in (49, 50, 51):
    runs, by, spread, vocab, held, shape, size = B.prepare(race)
    rows = B.two_named_rows(runs, held)
    print(f'== race {race}')
    c = collections.Counter((shape[x['run']['task']], x['k'], x['rep']) for x in rows if x['k'] not in ('revealed one',))
    for (sh, k, rep), n in sorted(c.items()):
        print(f'   {sh:7s} {k:15s} x{n:2d} spread {spread.get(B.S.key(rep), 0):3d} | {rep[:150]}')
