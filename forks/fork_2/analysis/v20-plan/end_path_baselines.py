"""Race baselines for the v20 plan's end-path changes, per agent: `train`, `sasu_v8` and the field.

Per race and agent: runs; passes; `process_requirement_missed`; declines that failed; placed orders that failed with
`request_not_met`; `did_not_finish`. Offline; reads public race harvests through the race-53 judge's loader
(`forks/fork_2/analysis/tools/g1_race_measures.py`).

Usage (repository root):  python3 -I -B forks/fork_2/analysis/v20-plan/end_path_baselines.py RAW_DIR [RAW_DIR ...]
"""
import collections
import os
import statistics
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import g1_race_measures as G  # noqa: E402

COLS = ('runs', 'passed', 'process_missed', 'declined_failed', 'ordered_request_not_met', 'did_not_finish')


def row(g):
    return (len(g), sum(r['passed'] for r in g),
            sum(r['category'] == 'process_requirement_missed' for r in g),
            sum(r['term'] == 'declined' and not r['passed'] for r in g),
            sum(r['term'] == 'placed_order' and r['category'] == 'request_not_met' for r in g),
            sum(r['category'] == 'did_not_finish' for r in g))


for raw in sys.argv[1:]:
    runs = G.load(raw)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['agent']].append(r)
    rows = {a: row(g) for a, g in by.items()}
    print(f'== {raw}: {len(runs)} runs, {len(by)} agents')
    print('  ' + f'{"agent":>14} ' + ' '.join(f'{c:>24}' for c in COLS))
    for a in ('train', 'sasu_v8'):
        if a in rows:
            print('  ' + f'{a:>14} ' + ' '.join(f'{v:>24}' for v in rows[a]))
    field = [v for a, v in rows.items() if a != 'train']
    print('  ' + f'{"field median":>14} ' + ' '.join(f'{statistics.median(c):>24g}' for c in zip(*field)))
