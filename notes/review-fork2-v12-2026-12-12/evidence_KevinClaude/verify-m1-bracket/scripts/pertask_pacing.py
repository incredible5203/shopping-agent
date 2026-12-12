"""Per task: pacing share of stacked questions (2+ properties asked); distribution across tasks, by shape."""
import sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-bracket/scripts')
import core, strict
for race in (49, 50, 51):
    runs, shape, held_b, _ = core.load(race)
    _, _, held = strict.strict_load(race)
    st = collections.defaultdict(collections.Counter)
    two = collections.defaultdict(collections.Counter)
    for r in runs:
        for x in r['msgs']:
            if len(x['asked']) < 2:
                continue
            st[r['task']]['pacing' if x['cls'] == 'pacing' else 'other'] += 1
            named = [p for p in x['asked'] if p in held[r['task']]]
            if len(named) >= 2:
                two[r['task']]['pacing' if x['cls'] == 'pacing' else 'other'] += 1
    for sh in ('one-item', 'several'):
        shares = sorted((c['pacing'] / sum(c.values()), sum(c.values()), t) for t, c in st.items() if sum(c.values()) >= 10 and ((shape[t] > 1) == (sh == 'several')))
        buckets = collections.Counter(min(int(s * 10), 9) for s, n, t in shares)
        print(f'race {race} {sh:8s} tasks(>=10 stacks) {len(shares):2d}  pacing-share deciles: ' + ' '.join(f'{b*10}-{b*10+9}%:{buckets[b]}' for b in range(10) if buckets[b]))
    for t, c in sorted(two.items()):
        s = st[t]
        print(f'     2+ named task {t} {"several" if shape[t]>1 else "one-item":8s} 2+named pacing {c["pacing"]}/{sum(c.values())}   all stacks in task pacing {s["pacing"]}/{sum(s.values())}')
