"""Scope C's R1 makes a held line the agent has marked sold out block the purchase. `Cairn.absorb` marks a listing
unavailable when any boolean field of it turns from true to false between two observations. This counts, over the race
bodies of races 50-54 (the race check's sources), every such flip by field name: if they all fall on stock fields, the
mark is a stock signal in race worlds. Each listing is a dict holding a `p-...` id under a key naming an id; its fields
are merged across the episode's observations, as `absorb` merges them.

usage (from /work/_tensor/oro): python3 -I -B private/oro/forks/fork_3/analysis/v7-build/race_check/stock_flips.py
"""
import collections
import glob
import gzip
import json
import os
import re

ROOTS = ['harvest/race50-2026-12-11/raw', 'harvest/race51-2026-12-12/raw', 'harvest/race52-2026-12-13/raw', 'harvest/race52-2026-12-13/raw2',
         'local-runs/wesley-2026-12-14/race53/raw', 'local-runs/wesley-2026-12-15/race54/raw']
PID = re.compile(r'^p-[0-9a-f]{12}$')
flips, eps_with, example = collections.Counter(), collections.Counter(), {}
episodes = 0


def walk(node, rows, seen, depth=0):
    if depth > 7:
        return
    if isinstance(node, dict):
        ident = next((v for k, v in node.items() if isinstance(v, str) and PID.match(v) and 'id' in k.lower()), None)
        if ident:
            old = rows.setdefault(ident, {})
            for k, v in node.items():
                if old.get(k) is True and v is False:
                    seen.add(k)
                    flips[k] += 1
                    example.setdefault(k, ident)
            old.update(node)
        for v in node.values():
            walk(v, rows, seen, depth + 1)
    elif isinstance(node, list):
        for v in node:
            walk(v, rows, seen, depth + 1)


for root in ROOTS:
    for path in sorted(glob.glob(os.path.join(root, 'feedback', '*', '*.json.gz'))):
        body = json.load(gzip.open(path)).get('body') or {}
        rows, seen = {}, set()
        episodes += 1
        for step in body.get('interaction') or []:
            for c in step.get('calls') or []:
                walk(c.get('observation'), rows, seen)
        for k in seen:
            eps_with[k] += 1
print(f'race bodies read (races 50-54): {episodes}')
print('boolean fields turning from true to false on the same listing within an episode (flips, episodes, an example listing):')
for k, n in flips.most_common():
    print(f'   {k!r}: {n} flips in {eps_with[k]} episodes (e.g. {example[k]})')
