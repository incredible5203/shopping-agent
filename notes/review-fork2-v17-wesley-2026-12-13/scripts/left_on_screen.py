"""One-item tasks, races 50-52: failed runs in which the accepted listing was on screen (shown in a reply) and the run
still ended on another listing or declined. For each group: how many steps were left at the first finishing call,
whether the accepted listing was shown before the run's first cart write, and how many shown listings the run left
unopened. Answers whether such failures come from running out of steps or from ending with unread rows on screen.

usage: python3 -I -B left_on_screen.py CACHE_DIR
"""
import collections
import os
import pickle
import statistics
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bodies as B  # noqa: E402

CACHE = sys.argv[1]
rows = []
for race in B.RACES:
    runs = B.load(race, CACHE)
    meta = {(r['agent'], r['task'], r['validator']): r for r in pickle.load(open(f'{CACHE}/runs{race}.pkl', 'rb'))}
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    accepted = {t: collections.Counter(frozenset(r['final']) for r in g if r['passed'] and r['term'] == 'placed_order' and r['final']) for t, g in by.items()}
    for r in runs:
        m = meta.get((r['agent'], r['task'], r['validator']))
        if not m or m['shape'] != 'one' or r['passed'] or not accepted[r['task']]:
            continue
        acc = accepted[r['task']]
        best = max(acc, key=lambda s: (len(s & set(r['final'])), acc[s]))
        missing = best - set(r['final'])
        if not missing:
            continue
        i = next(iter(missing))
        stage = 'carted, dropped' if i in r['carted'] else 'opened, not carted' if i in r['opened'] else 'shown, not opened' if i in r['shown'] else 'never shown'
        end = 'declined' if r['term'] == 'declined' else r['category']
        first_cart = min(r['carted'].values()) if r['carted'] else None
        unopened = sum(1 for j in r['shown'] if j not in r['opened'] and j not in r['carted'])
        rows.append(dict(race=race, group=B.group_of(r['agent']), agent=r['agent'], task=r['task'], stage=stage, end=end,
                         left=(m['limit'] - m['first_end_step']) if m.get('limit') and m.get('first_end_step') else None,
                         limit=m.get('limit'), steps=r['steps'], shown_at=r['shown'].get(i), first_cart=first_cart,
                         shown=len(r['shown']), opened=len(r['opened']), unopened=unopened,
                         before_cart=(r['shown'].get(i) is not None and first_cart is not None and r['shown'][i] <= first_cart)))

n_agent = collections.Counter()
for race in B.RACES:
    for g, n in collections.Counter(B.group_of(a) for a in {r['agent'] for r in B.load(race, CACHE)}).items():
        n_agent[g] += n
med = lambda xs: statistics.median(xs) if xs else float('nan')
for stage, ends in (('shown, not opened', ('not_the_best_option',)), ('shown, not opened', ('declined',)), ('opened, not carted', ('declined',)), ('opened, not carted', ('not_the_best_option',))):
    print(f"\n== accepted listing {stage}; run ended {' / '.join(ends)} (one-item tasks, races 50-52) ==")
    print('   group     runs  per agent-race   steps left at first finish: median (share with 5 or more)   accepted row shown before the first cart write   listings shown / opened (median)   step limit median')
    for g in ('train', 'sasu_v8', 'leaders', 'field'):
        rs = [r for r in rows if r['group'] == g and r['stage'] == stage and r['end'] in ends]
        if not rs:
            print(f'   {g:8s}     0')
            continue
        lefts = [r['left'] for r in rs if r['left'] is not None]
        print(f"   {g:8s}  {len(rs):4d}     {len(rs) / n_agent[g]:5.2f}            {med(lefts):5.1f} ({sum(x >= 5 for x in lefts) / max(len(lefts), 1):4.0%})"
              f"                                      {sum(r['before_cart'] for r in rs)}/{len(rs)}                                 {med([r['shown'] for r in rs]):5.0f} / {med([r['opened'] for r in rs]):3.0f}                      {med([r['limit'] for r in rs if r['limit']]):4.0f}")
print('\ncases of sasu_v8 and train (race, agent, task, stage, ending, steps left at first finish, limit, shown, opened):')
for r in sorted(rows, key=lambda r: (r['stage'], r['end'], r['race'], r['agent'])):
    if r['group'] in ('sasu_v8', 'train') and r['stage'] in ('shown, not opened', 'opened, not carted') and r['end'] in ('not_the_best_option', 'declined'):
        print(f"   {r['race']} {r['agent']:8s} {r['task']} {r['stage']:19s} {r['end']:20s} left {r['left']!s:>4s} of {r['limit']!s:>3s}; shown {r['shown']:3d}, opened {r['opened']:2d}; accepted shown at step {r['shown_at']}, first cart write at step {r['first_cart']}")
