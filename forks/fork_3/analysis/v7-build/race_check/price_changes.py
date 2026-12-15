"""Scope C's R3 re-reads the cart's listings after a refused checkout whose note says a price went up, so that scope B's
budget check binds on the new prices. That helps only if race stores show the new price on a listing after such a
refusal. This counts, over the race bodies of races 50-54, the changes of a listing's numeric price-like field (a key
naming price, amount, fee, cost or charge) between two observations of one episode, and how many came after a checkout
answer holding a `refusal` list.

usage (from /work/_tensor/oro): python3 -I -B private/oro/forks/fork_3/analysis/v7-build/race_check/price_changes.py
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
PRICE = re.compile(r'price|amount|fee|cost|charge', re.I)
changes, eps, after = collections.Counter(), collections.Counter(), collections.Counter()
episodes = 0


def number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def walk(node, rows, seen, refused, depth=0):
    if depth > 7:
        return
    if isinstance(node, dict):
        ident = next((v for k, v in node.items() if isinstance(v, str) and PID.match(v) and 'id' in k.lower()), None)
        if ident:
            old = rows.setdefault(ident, {})
            for k, v in node.items():
                if PRICE.search(k) and number(v) and number(old.get(k)) and v != old[k]:
                    changes[k] += 1
                    seen.add(k)
                    after[k] += refused
            old.update(node)
        for v in node.values():
            walk(v, rows, seen, refused, depth + 1)
    elif isinstance(node, list):
        for v in node:
            walk(v, rows, seen, refused, depth + 1)


for root in ROOTS:
    for path in sorted(glob.glob(os.path.join(root, 'feedback', '*', '*.json.gz'))):
        body = json.load(gzip.open(path)).get('body') or {}
        rows, seen, refused = {}, set(), False
        episodes += 1
        for step in body.get('interaction') or []:
            for c in step.get('calls') or []:
                obs = c.get('observation')
                walk(obs, rows, seen, refused)
                refused = refused or (isinstance(obs, dict) and bool(obs.get('refusal')))
        for k in seen:
            eps[k] += 1
print(f'race bodies read (races 50-54): {episodes}')
print('price-like fields of a listing that changed within an episode (changes, episodes, changes after a refused checkout):')
for k, n in changes.most_common():
    print(f'   {k!r}: {n} changes in {eps[k]} episodes; after a refusal {after[k]}')
