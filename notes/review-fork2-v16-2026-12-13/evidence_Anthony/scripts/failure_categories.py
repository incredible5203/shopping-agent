"""Anthony's v16 review: failure categories per agent in races 50-52, from the public harvest.

`not_the_best_option` is the race grade for an order that meets the requirements but is not the best listing under
the task's pick rule. If `pick_swap` (D1) rescued cheapest-pick orders in races, `train` should show fewer of these
than `sasu_v8` in races 51 (v8) and 52 (v13), where it carries D1, than in race 50 (v0), where it does not.

Usage: python3 -I -B failure_categories.py RAW [RAW ...]   (from the repository root)
"""
import collections
import os
import sys

TOOLS = os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', 'forks', 'fork_2', 'analysis', 'tools')
sys.path.insert(0, os.path.abspath(TOOLS))
sys.dont_write_bytecode = True
import g1_race_measures as G  # noqa: E402

KEYS = ('runs', 'passed', 'not_the_best_option', 'request_not_met', 'process_requirement_missed', 'did_not_finish',
        'needs_not_found', 'wrong_decline', 'other')

for raw in sys.argv[1:]:
    runs = G.load(raw)
    rows = collections.defaultdict(collections.Counter)
    for r in runs:
        c = rows[r['agent'] if r['agent'] in ('train', 'sasu_v8') else 'field']
        c['runs'] += 1
        if r['passed']:
            c['passed'] += 1
        else:
            k = r['category'] if r['category'] in KEYS else 'other'
            c[k] += 1
    print('==', os.path.basename(os.path.dirname(raw.rstrip('/'))))
    print('   ' + ' '.join(f'{k[:14]:>14}' for k in ('agent',) + KEYS))
    for a in ('train', 'sasu_v8', 'field'):
        print('   ' + f'{a:>14} ' + ' '.join(f'{rows[a][k]:>14}' for k in KEYS))
