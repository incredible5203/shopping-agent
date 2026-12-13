"""Declines per group over races 50-52: how many, how many failed, and how many fell on passable tasks.

A decline is a run that ended by declining. "Passable" = some harvested run passed the task by ordering.
Leaders are the nine of bodies.LEADERS; their figures are means per agent and race.

usage: python3 -I -B declines.py <dir with runs5x.pkl>
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bodies as B  # noqa: E402

rows = []
for race in (50, 51, 52):
    rows += pickle.load(open(os.path.join(sys.argv[1], f'runs{race}.pkl'), 'rb'))
by_task = collections.defaultdict(list)
for r in rows:
    by_task[(r['race'], r['task'])].append(r)
passable = {k for k, rs in by_task.items() if any(r['passed'] and r['term'] == 'placed_order' for r in rs)}
print('group      agent-races   declines   failed   failed share   on passable tasks     (totals for train and sasu_v8; mean per agent and race for the others)')
for g in ('train', 'sasu_v8', 'leaders', 'field'):
    rs = [r for r in rows if B.group_of(r['agent']) == g]
    n = len({(r['agent'], r['race']) for r in rs})
    d = [r for r in rs if r['term'] == 'declined']
    k = 1 if g in ('train', 'sasu_v8') else n
    print(f"{g:10s} {n:6d}       {len(d) / k:7.1f}  {sum(not r['passed'] for r in d) / k:7.1f}      {sum(not r['passed'] for r in d) / max(len(d), 1):5.1%}        {sum((r['race'], r['task']) in passable for r in d) / k:7.1f}")
for race in (50, 51, 52):
    cells = []
    for g in ('train', 'sasu_v8', 'leaders'):
        rs = [r for r in rows if B.group_of(r['agent']) == g and r['race'] == race]
        n = len({r['agent'] for r in rs}) or 1
        d = [r for r in rs if r['term'] == 'declined']
        cells.append(f"{g} {len(d) / n:.1f} declines, {sum((r['race'], r['task']) in passable for r in d) / n:.1f} on passable tasks")
    print(f"   race {race}: " + '; '.join(cells))
