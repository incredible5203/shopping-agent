"""Phase-2 study (a): cheaper rows left unread at the finish, on one-item tasks of races 49-52.

A task has a cheapest rule when some harvested run failed it as "not the best option". Its accepted listing is what
the passing runs ordered. For a run that ordered one listing (the pick), U is the set of listings shown to it before
its first finishing call that cost less than the pick and that it never opened or carted.

Reported per group (train, sasu_v8, the nine leaders, the rest of the field):
  1. the direction of the rule: in "not the best option" failures, how often the accepted listing costs less than the pick;
  2. those failures by where the accepted listing was lost, and for "shown, not opened" the size of U, the place of
     the accepted listing in U by price, and the steps left at the first finishing call;
  3. what one rule would do: at the finish, open the rows of U cheapest first while steps allow (two steps kept
     for the swap and the checkout). A failure counts as within reach when the accepted listing's place in U is
     within that allowance;
  4. the cost side: on the same tasks, the size of U in runs that passed.

usage: python3 -I -B cheaper_unread.py CACHE_DIR
"""
import collections
import os
import pickle
import statistics
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import racedata as R  # noqa: E402

CACHE = sys.argv[1]
KEEP = 2
rows, n_agent = [], collections.Counter()
for race in R.RACES:
    runs, _, _ = R.load(race, CACHE)
    meta = {(m['agent'], m['task'], m['validator']): m for m in pickle.load(open(f'{CACHE}/runs{race}.pkl', 'rb'))}
    for g, n in collections.Counter(R.group_of(a) for a in {r['agent'] for r in runs}).items():
        n_agent[g] += n
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    for t, g in by.items():
        accepted = collections.Counter(next(iter(r['final'])) for r in g if r['passed'] and r['term'] == 'placed_order' and len(r['final']) == 1)
        cheapest_rule = any(r['category'] == 'not_the_best_option' for r in g)
        for r in g:
            m = meta.get((r['agent'], r['task'], r['validator']))
            if not m or m['shape'] != 'one' or not accepted or len(r['final']) != 1 or r['term'] != 'placed_order':
                continue
            pick = next(iter(r['final']))
            pp = r['price'].get(pick)
            fin = (m['first_end_step'] - 1) if m.get('first_end_step') else r['steps']
            acc = max(accepted, key=accepted.get)
            best = min(accepted, key=lambda i: (r['price'].get(i, 1e18), -accepted[i]))
            target = pick if pick in accepted else (best if best in r['shown'] else acc)
            U = sorted((r['price'][i], i) for i, s in r['shown'].items() if s < fin and i in r['price'] and pp is not None and r['price'][i] < pp
                       and i not in r['opened'] and i not in r['carted'])
            place = next((k + 1 for k, (_, i) in enumerate(U) if i in accepted), None)
            stage = 'accepted pick' if pick in accepted else 'carted, dropped' if any(i in r['carted'] for i in accepted) else \
                'opened, not carted' if any(i in r['opened'] for i in accepted) else 'shown, not opened' if any(i in r['shown'] for i in accepted) else 'never shown'
            ap = min((r['price'][i] for i in accepted if i in r['price']), default=None)
            if ap is None:   # the accepted listing's price from any run of the task
                ap = min((x['price'][i] for x in g for i in accepted if i in x['price']), default=None)
            rows.append(dict(race=race, group=R.group_of(r['agent']), agent=r['agent'], task=t, passed=r['passed'], category=r['category'],
                             cheapest_rule=cheapest_rule, stage=stage, U=len(U), place=place, left=(m['limit'] - m['first_end_step']) if m.get('limit') and m.get('first_end_step') else None,
                             pick_price=pp, accepted_price=ap, shown=len(r['shown']), opened=len(r['opened']),
                             searches_after=sum(1 for c in r['calls'] if c[2] == 'search' and any(r['shown'].get(i, 1e9) < c[0] for i in accepted))))

med = lambda xs: statistics.median(xs) if xs else float('nan')
nb = [r for r in rows if r['category'] == 'not_the_best_option']
both = [r for r in nb if r['pick_price'] is not None and r['accepted_price'] is not None]
print(f'1. "not the best option" failures with a single-line order on one-item tasks: {len(nb)}; with both prices known {len(both)};'
      f" accepted listing cheaper than the pick in {sum(r['accepted_price'] < r['pick_price'] for r in both)}, dearer in {sum(r['accepted_price'] > r['pick_price'] for r in both)}, equal in {sum(r['accepted_price'] == r['pick_price'] for r in both)}")
print('\n2. those failures by where the accepted listing was lost (runs per agent and race)')
print('   group     agent-races   never shown   shown, not opened   opened, not carted   carted, dropped    all')
for g in ('train', 'sasu_v8', 'leaders', 'field'):
    rs = [r for r in nb if r['group'] == g]
    c = collections.Counter(r['stage'] for r in rs)
    k = n_agent[g]
    print(f"   {g:8s}  {k:6d}          {c['never shown'] / k:5.2f}          {c['shown, not opened'] / k:5.2f}               {c['opened, not carted'] / k:5.2f}              {c['carted, dropped'] / k:5.2f}       {len(rs) / k:5.2f}")
print('\n   "shown, not opened": the cheaper unread rows at the finish (U), the accepted listing\'s place in U by price, steps left')
print('   group     runs   U median (max)   place median (max)   steps left median   within reach of the rule (place <= steps left - 2)   place <= 3   searches made after the accepted row was shown: median')
for g in ('train', 'sasu_v8', 'leaders', 'field', 'all'):
    rs = [r for r in nb if (g == 'all' or r['group'] == g) and r['stage'] == 'shown, not opened' and r['place']]
    if not rs:
        print(f'   {g:8s}     0')
        continue
    reach = [r for r in rs if r['left'] is not None and r['place'] <= r['left'] - KEEP]
    print(f"   {g:8s}  {len(rs):4d}   {med([r['U'] for r in rs]):5.1f} ({max(r['U'] for r in rs):3d})     {med([r['place'] for r in rs]):5.1f} ({max(r['place'] for r in rs):3d})        {med([r['left'] for r in rs if r['left'] is not None]):5.1f}"
          f"               {len(reach):3d} of {len(rs):3d}                                    {sum(r['place'] <= 3 for r in rs):3d}        {med([r['searches_after'] for r in rs]):5.1f}")
print('\n3. the rule on every failure it could touch (not the best option; accepted listing shown and unread): runs within reach, per agent and race')
for g in ('train', 'sasu_v8', 'leaders', 'field'):
    rs = [r for r in nb if r['group'] == g and r['stage'] == 'shown, not opened' and r['place']]
    reach = [r for r in rs if r['left'] is not None and r['place'] <= r['left'] - KEEP]
    print(f"   {g:8s}  touched {len(rs) / n_agent[g]:5.2f}   within reach {len(reach) / n_agent[g]:5.2f}")
print('\n4. the cost side: runs that passed on cheapest-rule tasks (one item): cheaper unread rows at the finish')
print('   group     runs   U = 0    U 1-3    U 4-10   U > 10   U median   steps left median   runs whose U exceeds steps left - 2')
for g in ('train', 'sasu_v8', 'leaders', 'field'):
    rs = [r for r in rows if r['group'] == g and r['passed'] and r['cheapest_rule'] and r['pick_price'] is not None]
    if not rs:
        continue
    n = len(rs)
    print(f"   {g:8s}  {n:4d}   {sum(r['U'] == 0 for r in rs) / n:5.0%}   {sum(1 <= r['U'] <= 3 for r in rs) / n:5.0%}    {sum(4 <= r['U'] <= 10 for r in rs) / n:5.0%}    {sum(r['U'] > 10 for r in rs) / n:5.0%}     {med([r['U'] for r in rs]):5.1f}       {med([r['left'] for r in rs if r['left'] is not None]):5.1f}"
          f"                 {sum(r['left'] is not None and r['U'] > r['left'] - KEEP for r in rs):4d} ({sum(r['left'] is not None and r['U'] > r['left'] - KEEP for r in rs) / n:.0%})")
print('\n5. cases of sasu_v8 and train (shown, not opened): race, agent, task, U, place, steps left, pick price, accepted price, shown, opened')
for r in sorted(nb, key=lambda r: (r['race'], r['agent'], r['task'])):
    if r['group'] in ('sasu_v8', 'train') and r['stage'] == 'shown, not opened':
        print(f"   {r['race']} {r['agent']:8s} {r['task']}  U {r['U']:3d}  place {r['place']!s:>4s}  left {r['left']!s:>3s}  pick {r['pick_price']}  accepted {r['accepted_price']}  shown {r['shown']}, opened {r['opened']}, searches after it was shown {r['searches_after']}")
