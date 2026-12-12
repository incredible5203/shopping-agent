"""Is pacing a per-task shopper trait? Per task: stacked questions, paced ones; exact-zero tasks; in pacing tasks,
pacing by number of held-back properties named (strict held) and position; per (task, agent) consistency."""
import sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-bracket/scripts')
import core, strict
def fmt(c):
    n = sum(c.values())
    return f'n={n:5d}  ' + ', '.join(f'{a} {b/n:.0%}' for a, b in c.most_common(5)) if n else 'n=0'
for race in (49, 50, 51):
    runs, shape, _, _ = core.load(race)
    _, _, held = strict.strict_load(race)
    st = collections.defaultdict(collections.Counter)
    for r in runs:
        for x in r['msgs']:
            if len(x['asked']) >= 2:
                st[r['task']]['pacing' if x['cls'] == 'pacing' else 'other'] += 1
    pac_tasks = {t for t, c in st.items() if c['pacing'] > 0}
    zero = [t for t, c in st.items() if c['pacing'] == 0]
    low = [t for t, c in st.items() if 0 < c['pacing'] / sum(c.values()) < 0.15]
    print(f'== race {race}: tasks with stacked questions {len(st)}; exactly zero pacing {len(zero)}; any pacing {len(pac_tasks)} (of which <15% share: {len(low)})')
    for sh in ('one-item', 'several'):
        ts = [t for t in st if (shape[t] > 1) == (sh == 'several')]
        pt = [t for t in ts if t in pac_tasks]
        print(f'   {sh:8s} tasks {len(ts):2d}, pacing tasks {len(pt):2d} ({len(pt)/len(ts):.0%})')
    # inside pacing tasks vs non-pacing tasks: reply by number of held-back named, stacked questions only
    tab = collections.defaultdict(collections.Counter)
    agent_cons = collections.Counter()
    per_ta = collections.defaultdict(collections.Counter)
    for r in runs:
        t = r['task']
        for x in r['msgs']:
            if len(x['asked']) < 2:
                continue
            nh = sum(1 for p in x['asked'] if p in held[t])
            pos1 = bool(x['asked']) and x['asked'][0] in held[t]
            k = ('pacing task' if t in pac_tasks else 'non-pacing task', 'several' if shape[t] > 1 else 'one-item',
                 '0 held' if nh == 0 else ('1 held, first' if pos1 else '1 held, later') if nh == 1 else '2+ held')
            tab[k][x['cls']] += 1
            if t in pac_tasks:
                per_ta[(t, r['agent'])]['pacing' if x['cls'] == 'pacing' else 'other'] += 1
    for k in sorted(tab):
        print(f'   {k[0]:15s} {k[1]:8s} {k[2]:14s} ' + fmt(tab[k]))
    # agent consistency inside pacing tasks: share of (task, agent) cells with >=2 stacked questions that got any pacing
    cells = [c for c in per_ta.values() if sum(c.values()) >= 2]
    print(f'   pacing tasks: (task, agent) cells with >=2 stacked questions: {len(cells)}; with any pacing reply: {sum(1 for c in cells if c["pacing"])}')
