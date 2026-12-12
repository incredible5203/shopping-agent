"""The December 11 cover/depth numbers (cover_depth_probe.py: race 49 'all items stacked' -3.1, race 50 +4.8) and the
several_items_probe.py style split (+3.7/-2.0, +7.2/+0.0), recomputed with the tools' own classification and
task-level confidence intervals; plus the policy-level mixture of the two stacked styles."""
import collections, statistics, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/mirror/forks/fork_2/analysis/tools')
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import decline_probe as D
import several_items_probe as SI
import statlib as st

def summarize(name, diffs):
    m, lo, hi, p = st.t_ci(diffs); blo, bhi = st.boot_ci(diffs); sg = st.sign_test(diffs)
    print(f'   {name:44s} tasks {len(diffs):3d}: passed {m:+.3f} t95 [{lo:+.3f},{hi:+.3f}] p={p:.3f} boot95 [{blo:+.3f},{bhi:+.3f}] sign {sg[0]}+/{sg[1]}- p={sg[2]:.3f}')

for race, raw in ((49, '/work/_tensor/oro/harvest/race49-2026-12-10/raw'), (50, '/work/_tensor/oro/harvest/race50-2026-12-11/raw'),
                  (51, '/work/_tensor/oro/harvest/race51-2026-12-12/raw')):
    eps = D.load(raw)
    print(f'== race {race}')
    # cover_depth_probe classification
    items_of = collections.defaultdict(set); per = collections.defaultdict(list); rows = []
    for n, b, c in eps:
        msgs = SI.messages_of(c)
        its = {i for a, _ in msgs for i, _ in a}
        per[b['task_id']].append(len(its)); rows.append((n, b, msgs, its))
    several = {t for t, v in per.items() if statistics.median(v) >= 2}
    ntask = {t: max(1, sorted(per[t])[int(len(per[t]) * 0.9) - 1]) for t in per}
    cells = collections.defaultdict(lambda: collections.defaultdict(list))
    style_cells = collections.defaultdict(lambda: collections.defaultdict(list))
    for n, b, msgs, its in rows:
        t = b['task_id']
        if t not in several or not msgs:
            continue
        cover = 'all items' if len(its) >= ntask[t] else 'some items'
        depth = 'stacked' if sum(len(p) for a, _ in msgs for _, p in a) > len(msgs) else 'single'
        cells[t][(cover, depth)].append(float(b['passed']))
        first = sum(len(p) for _, p in msgs[0][0])
        paced = any(SI.PACING.search(r) for _, r in msgs)
        style = 'single' if all(sum(len(p) for _, p in a) == 1 for a, _ in msgs) else (
            'stacked, then pacing' if first >= 2 and paced else 'stacked, no pacing' if first >= 2 else 'single first, later stacked')
        style_cells[t][style].append(float(b['passed']))
        if first >= 2:
            style_cells[t]['first stacked (both)'].append(float(b['passed']))
        else:
            style_cells[t]['first single (both)'].append(float(b['passed']))
    base = ('all items', 'single')
    diffs = [st.mean(g[('all items', 'stacked')]) - st.mean(g[base]) for g in cells.values() if g.get(base) and g.get(('all items', 'stacked'))]
    summarize("cover_depth: 'all items, stacked' minus 'all items, single'", diffs)
    for style in ('stacked, no pacing', 'stacked, then pacing'):
        diffs = [st.mean(g[style]) - st.mean(g['single']) for g in style_cells.values() if g.get('single') and g.get(style)]
        summarize(f"several_items: '{style}' minus 'single'", diffs)
    diffs = [st.mean(g['first stacked (both)']) - st.mean(g['single']) for g in style_cells.values() if g.get('single') and g.get('first stacked (both)')]
    summarize("policy mixture: first stacked (paced or not) minus 'single'", diffs)
    diffs = [st.mean(g['first stacked (both)']) - st.mean(g['first single (both)']) for g in style_cells.values() if g.get('first single (both)') and g.get('first stacked (both)')]
    summarize("first stacked minus first single (any later)", diffs)
