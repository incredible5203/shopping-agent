"""Held-back properties per task (strict and broad) by task type (pacing / non-pacing), per race; and how many
stacked questions in pacing tasks named a held-back property at all."""
import sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-bracket/scripts')
import core, strict
for race in (49, 50, 51):
    runs, shape, held_b, _ = core.load(race)
    _, _, held_s = strict.strict_load(race)
    st = collections.defaultdict(collections.Counter)
    for r in runs:
        for x in r['msgs']:
            if len(x['asked']) >= 2:
                st[r['task']]['pacing' if x['cls'] == 'pacing' else 'other'] += 1
    pac = {t for t, c in st.items() if c['pacing']}
    for name, held in (('strict', held_s), ('broad', held_b)):
        for typ in ('pacing', 'non-pacing'):
            ts = [t for t in st if (t in pac) == (typ == 'pacing')]
            dist = collections.Counter(min(len(held[t]), 4) for t in ts)
            print(f'race {race} {name:6s} {typ:10s} tasks {len(ts):2d}  held-back per task: ' + ' '.join(f'{k}{"+" if k==4 else ""}:{dist[k]}' for k in range(5)) + f'   tasks with 2+ held: {sum(1 for t in ts if len(held[t])>=2)}')
