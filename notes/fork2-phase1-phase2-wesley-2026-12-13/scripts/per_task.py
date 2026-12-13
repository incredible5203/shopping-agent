"""Passes per task and arm over the one-item cells, and the per-task differences between arms.

Reads run folders CELL-ARM-sSEED under the root given (cells A, B, C, D; seeds 0 to 3). v17w is read on seeds 0
and 1 only, the seeds it ran whole.

usage: python3 -I -B per_task.py RUN_ROOT
"""
import collections
import glob
import json
import os
import sys

sys.dont_write_bytecode = True
root = sys.argv[1].rstrip('/')
res = collections.defaultdict(dict)
for arm in ('ctl', 'gtq', 'gtqi', 'gtqip', 'v17', 'wide', 'v17w'):
    for d in glob.glob(f'{root}/*-{arm}-s[0-9]'):
        if not os.path.isdir(d):
            continue
        cell, _, seed = os.path.basename(d).rsplit('-', 2)
        if cell not in ('A', 'B', 'C', 'D') or (arm == 'v17w' and seed not in ('s0', 's1')):
            continue
        for line in open(d + '/episodes.jsonl'):
            e = json.loads(line)
            res[(e['task'], arm)][(cell, seed)] = bool(e['verdict'].get('correct'))
tasks = sorted({t for t, _ in res})
arms = ('ctl', 'gtq', 'gtqi', 'gtqip', 'v17', 'wide')
print('Passes per task over the one-item cells A, B, C, D and seeds 0 to 3 (of 16), by arm; v17 and v17w on seeds 0 and 1 (of 8).')
print('Arms: ctl the control (source under the ceiling); gtq, gtqi, gtqip the chain; v17; wide the source at its own limits; v17w v17 at those limits.\n')
print('task            ' + ''.join(f'{a:>7s}' for a in arms) + '   | v17(s01) v17w(s01) |  wide-ctl   gtq-ctl   gtqi-gtq   gtqip-gtqi   v17-gtqip   v17-wide')
rows = []
for t in tasks:
    c = {a: sum(res[(t, a)].values()) for a in arms}
    v01 = sum(v for (cell, s), v in res[(t, 'v17')].items() if s in ('s0', 's1'))
    rows.append((c['wide'] - c['ctl'], t, c, v01, sum(res[(t, 'v17w')].values())))
tot = collections.Counter()
for d, t, c, v01, w01 in sorted(rows, reverse=True):
    print(f"{t}  " + ''.join(f'{c[a]:7d}' for a in arms) + f"   |   {v01:3d}      {w01:3d}     |   {c['wide'] - c['ctl']:+3d}       {c['gtq'] - c['ctl']:+3d}       {c['gtqi'] - c['gtq']:+3d}         "
          f"{c['gtqip'] - c['gtqi']:+3d}          {c['v17'] - c['gtqip']:+3d}        {c['v17'] - c['wide']:+3d}")
    for a in arms:
        tot[a] += c[a]
    tot['v01'] += v01
    tot['w01'] += w01
print('all 30 tasks    ' + ''.join(f'{tot[a]:7d}' for a in arms) + f"   |   {tot['v01']:3d}      {tot['w01']:3d}     |   {tot['wide'] - tot['ctl']:+3d}       {tot['gtq'] - tot['ctl']:+3d}       {tot['gtqi'] - tot['gtq']:+3d}         "
      f"{tot['gtqip'] - tot['gtqi']:+3d}          {tot['v17'] - tot['gtqip']:+3d}        {tot['v17'] - tot['wide']:+3d}")
print('\nthe two cheapest-rule tasks where a second judgment decides, pass (P) or not (-) by cell and seed 0 to 3:')
for t in ('t-b47de9595e', 't-32cbbe307e'):
    for a in ('ctl', 'wide', 'v17', 'v17w'):
        print(f'   {t} {a:5s} ' + ' '.join(f'{cell}:' + ''.join(('P' if res[(t, a)][(cell, f's{s}')] else '-') if (cell, f's{s}') in res[(t, a)] else ' ' for s in range(4)) for cell in 'ABCD'))
