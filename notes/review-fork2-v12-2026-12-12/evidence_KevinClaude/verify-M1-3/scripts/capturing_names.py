"""Which earlier properties capture? Per (task, item category of the point): distinct earlier properties (listed
directly before a lone item-matched point, one property before it) that captured in the majority of their asks vs
passed. If capture is 'hidden decoys' like the practice world's (2 per item), the capturing names per item should be
few (about 2) and recur across agents."""
import sys, collections, statistics
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-3/scripts')
import vlib as V
import replay as RP
for race in (49, 50, 51):
    runs, by, tasks = RP.data(race)
    G = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in runs:
        task = tasks[r['task']]
        if task['shape'] != 'several' or task['pool'] != 'confused' or task['pacing_n'] >= 3:
            continue
        for asks, st, ce in RP.msgs_of(r, task):
            if len(asks) < 2:
                continue
            pts = [i for i, (s, h) in enumerate(st) if s == 'point']
            if len(pts) != 1 or pts[0] != 1:
                continue
            j = pts[0]
            ok = V.answered(ce, st[j][1])
            item = (r['task'], st[j][1])     # point identifies the item
            for p, _ in asks[:j]:
                G[item][p].append(ok)
    caps, passes, items = [], [], 0
    for item, names in G.items():
        decided = {p: v for p, v in names.items() if len(v) >= 2}
        if not decided:
            continue
        items += 1
        # a name 'captures' when every question it preceded (alone before the point) failed
        c = [p for p, v in decided.items() if not any(v)]
        ps = [p for p, v in decided.items() if all(v)]
        caps.append(len(c)); passes.append(len(ps))
    print(f'race {race}: items with >=1 earlier name seen twice {items}; per item: names never passing (mean {statistics.mean(caps):.1f}, '
          f'dist {dict(sorted(collections.Counter(caps).items()))}); names always passing (mean {statistics.mean(passes):.1f})')
