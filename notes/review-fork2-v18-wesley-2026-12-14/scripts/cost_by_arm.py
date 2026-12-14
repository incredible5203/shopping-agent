"""What arms cost on the same cells: mean, 90th percentile and dearest episode by the number of items, and the sum.

For finding F5 of the v18 review (f5-root-cause.md): the build beside the arm that is the source's functions at
the source's own spend limits. Reads run folders CELL-ARM-sSEED under the roots given, each run once, for the cells
and arms named.

usage: python3 -I -B cost_by_arm.py ARM,ARM CELL,CELL ROOT [ROOT ...]
"""
import collections
import glob
import json
import os
import sys

sys.dont_write_bytecode = True
arms, cells, roots = sys.argv[1].split(','), sys.argv[2].split(','), sys.argv[3:]
cost = collections.defaultdict(list)
seen = set()
for root in roots:
    for run in sorted(glob.glob(root.rstrip('/') + '/*-s[0-9]*')):
        real = os.path.realpath(run)
        if real in seen or not os.path.isdir(run) or not os.path.exists(run + '/summary.json'):
            continue
        seen.add(real)
        cell, arm, seed = os.path.basename(run).rsplit('-', 2)
        if arm not in arms or cell not in cells:
            continue
        for line in open(run + '/episodes.jsonl'):
            ep = json.loads(line)
            cost[arm, ep['task'].count('+') + 1].append(ep.get('cost_usd') or 0)
for arm in arms:
    for n in sorted({k[1] for k in cost if k[0] == arm}):
        xs = sorted(cost[arm, n])
        print(f"   {arm:6s} {n} item(s): episodes {len(xs):4d}, mean ${sum(xs) / len(xs):.4f}, 90th percentile ${xs[int(len(xs) * 0.9)]:.4f}, dearest ${xs[-1]:.4f}")
    every = [c for k, v in cost.items() if k[0] == arm for c in v]
    print(f"   {arm:6s} all: {len(every)} episodes, ${sum(every):.2f}")
