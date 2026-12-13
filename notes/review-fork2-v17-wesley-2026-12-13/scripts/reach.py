"""Why a run failed "not the best option", or declined a task others passed: did it ever reach the accepted listing?

For each race 50-52 and each agent group (train, sasu_v8, the consistent leaders), every failed run of the two kinds is
classed by how far the run got with the task's accepted listings (the lines of the field's passing orders):
- never shown: no accepted listing of the missing item appeared in any reply;
- shown, not opened: it appeared in a reply but was never named in a call;
- opened, not carted: it was named in a non-cart call (a view or a compare) but never put in the cart;
- carted, then dropped: it was in the cart and was not in the final order.

Reads the public bodies through bodies.py; roles are not needed.

usage: python3 -I -B reach.py [CACHE_DIR]
"""
import collections
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bodies as B  # noqa: E402

CACHE = sys.argv[1] if len(sys.argv) > 1 else None

for race in B.RACES:
    runs = B.load(race, CACHE)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    accepted = {}
    for t, g in by.items():
        carts = [frozenset(r['final']) for r in g if r['passed'] and r['term'] == 'placed_order' and r['final']]
        accepted[t] = collections.Counter(carts)
    print(f'\n################ race {race}')
    for kind, test in (('not_the_best_option', lambda r: not r['passed'] and r['category'] == 'not_the_best_option'),
                       ('declined on a task some run passed by ordering', lambda r: r['term'] == 'declined' and not r['passed']),
                       ('request_not_met with an order placed', lambda r: not r['passed'] and r['category'] == 'request_not_met' and r['term'] == 'placed_order')):
        print(f'\n== {kind} ==')
        print('   group     runs   on tasks with a passing order | never shown  shown-not-opened  opened-not-carted  carted-then-dropped  final already accepted?')
        for grp in ('train', 'sasu_v8', 'leaders', 'field'):
            rs = [r for r in runs if B.group_of(r['agent']) == grp and test(r)]
            n_agents = len({r['agent'] for r in runs if B.group_of(r['agent']) == grp}) or 1
            c = collections.Counter()
            with_acc = 0
            for r in rs:
                acc = accepted[r['task']]
                if not acc:
                    continue
                with_acc += 1
                # the accepted cart closest to the run's final order: most lines shared
                best = max(acc, key=lambda s: (len(s & set(r['final'])), acc[s]))
                missing = best - set(r['final'])
                if not missing:
                    c['final already accepted'] += 1
                    continue
                stage = 3
                for i in missing:
                    s = 3 if i in r['carted'] else 2 if i in r['opened'] else 1 if i in r['shown'] else 0
                    stage = min(stage, s)
                c[('never shown', 'shown-not-opened', 'opened-not-carted', 'carted-then-dropped')[stage]] += 1
            k = 1 / n_agents
            print(f"   {grp:8s} {len(rs) * k:6.1f}   {with_acc * k:6.1f}                        | {c['never shown'] * k:8.1f}  {c['shown-not-opened'] * k:12.1f}  {c['opened-not-carted'] * k:14.1f}"
                  f"  {c['carted-then-dropped'] * k:14.1f}  {c['final already accepted'] * k:14.1f}")
