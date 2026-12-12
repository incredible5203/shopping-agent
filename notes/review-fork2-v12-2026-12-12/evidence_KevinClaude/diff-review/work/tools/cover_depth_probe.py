"""Item coverage against stacking in several-item tasks, within tasks (next update after v3; Wesley's F8).

Reads the public race feedback harvested by notes/qualifying-replica/collect.py (kept outside the repository). Nothing
downloaded is executed.

**Coverage.** An episode covers "all items" when it asked about as many distinct items as the task's 90th-percentile
episode.

**Depth.** An episode is "stacked" when its messages asked more properties than messages.

v1 to v3 ask about all items, one property each, when messages are short (P-D, from race 48). Each other cell is
compared with that one, within the several-item tasks that have both.

Usage: python3 -I cover_depth_probe.py RAW_DIR
"""
import sys, collections, statistics
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
import decline_probe as D, several_items_probe as S
raw = sys.argv[1]
eps = D.load(raw)
items_of = collections.defaultdict(set); per = collections.defaultdict(list); rows = []
for n, b, c in eps:
    msgs = S.messages_of(c)
    its = {i for a, _ in msgs for i, _ in a}
    items_of[b['task_id']] |= its; per[b['task_id']].append(len(its))
    rows.append((n, b, msgs, its))
several = {t for t, v in per.items() if statistics.median(v) >= 2}
# items per task: the most common episode item count's max (robust): use max over episodes of distinct items, capped by 90th pct
ntask = {t: max(1, sorted(per[t])[int(len(per[t]) * 0.9) - 1]) for t in per}
cells = collections.defaultdict(lambda: collections.defaultdict(list))
for n, b, msgs, its in rows:
    t = b['task_id']
    if t not in several or not msgs: continue
    cover = 'all items' if len(its) >= ntask[t] else 'some items'
    depth = 'stacked' if sum(len(p) for a, _ in msgs for _, p in a) > len(msgs) else 'single'
    cells[t][(cover, depth)].append((b['passed'], b.get('failure_category') == 'process_requirement_missed'))
tot = collections.defaultdict(list)
for t, g in cells.items():
    for k, v in g.items(): tot[k] += v
print('pooled:')
for k, v in sorted(tot.items()):
    print(f'  {k[0]:10s} {k[1]:8s} n={len(v):4d} passed {sum(p for p, _ in v)/len(v):5.1%} process missed {sum(m for _, m in v)/len(v):5.1%}')
print('within tasks, against (all items, single):')
base = ('all items', 'single')
for k in [('all items', 'stacked'), ('some items', 'stacked'), ('some items', 'single')]:
    dp, dm = [], []
    for t, g in cells.items():
        if g.get(base) and g.get(k):
            r = lambda v, i: sum(x[i] for x in v) / len(v)
            dp.append(r(g[k], 0) - r(g[base], 0)); dm.append(r(g[k], 1) - r(g[base], 1))
    if dp: print(f'  {k[0]:10s} {k[1]:8s} tasks {len(dp):3d}: passed {statistics.mean(dp):+.1%} process missed {statistics.mean(dm):+.1%}')
