"""One-item replica tasks, task by task: how a group of arms fared against a reference group, with the failure
categories of each. Cells A to D; every run folder CELL-ARM-sSEED under ROOT whose arm is named.

usage: python3 -I -B replica_tasks.py GROUP_ROOT GROUP_ARMS REFERENCE_ROOT REFERENCE_ARMS
       (arms comma-separated; every seed found is read)
"""
import collections
import glob
import json
import os
import sys

groot, group, rroot, ref = sys.argv[1], sys.argv[2].split(','), sys.argv[3], sys.argv[4].split(',')


def read(root, arms):
    out = collections.defaultdict(list)
    for arm in arms:
        for run in glob.glob(os.path.join(root, f'[ABCD]-{arm}-s*')):
            if not os.path.exists(os.path.join(run, 'summary.json')):
                continue
            for line in open(os.path.join(run, 'episodes.jsonl')):
                e = json.loads(line)
                out[e['task']].append((e.get('verdict') or {}).get('category'))
    return out


a, b = read(groot, group), read(rroot, ref)
print(f'group {group}; reference {ref}')
print('task           group: passed of runs, failures              reference: passed of runs, failures')
totals = collections.Counter()
for t in sorted(set(a) | set(b), key=lambda t: (sum(c == 'correct' for c in a.get(t, [])) / max(1, len(a.get(t, []))))):
    x, y = a.get(t, []), b.get(t, [])
    if all(c == 'correct' for c in x + y):
        continue
    fx = collections.Counter(c for c in x if c != 'correct')
    fy = collections.Counter(c for c in y if c != 'correct')
    totals.update(fx)
    print(f"{t}   {sum(c == 'correct' for c in x):2d} of {len(x):2d} {dict(fx)}".ljust(64) + f"{sum(c == 'correct' for c in y):2d} of {len(y):2d} {dict(fy)}")
print('the group\'s failures by category:', dict(totals.most_common()))
