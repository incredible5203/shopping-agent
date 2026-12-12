"""Does a reply ever state two held-back requirements at once (M1: 'a message counts for one subject')?"""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/scripts')
import common as C
import stacked as ST
for race in (49, 50, 51):
    runs, tasks = ST.prepare(race)
    c = collections.Counter(); ex = None
    for r in runs:
        held = tasks[r['task']]['held']
        for (m, rep), (kind, props) in zip(r['pairs'], r['rc']):
            if kind != 'requirement':
                continue
            k = len(props & held)
            c[min(k, 2)] += 1
            if k >= 2 and ex is None:
                ex = rep
    print(race, 'requirement replies by number of held-back properties named:', dict(sorted(c.items())), '| e.g.', (ex or '')[:160])
