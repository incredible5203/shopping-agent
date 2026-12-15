"""R1 of the v21 plan: does a per-item budget ("1200 each") mean the unit price or the line's total?

The request text is not in the public bodies of races 49-54, and the qualifying episodes' 4,453 requests
(notes/qualifying-replica/data/episodes.jsonl.gz) hold no per-item budget at all (checked first, printed below). What
remains: agents and shoppers sometimes restate the request in their messages. This finds every message of races
49-54 that pairs a figure with "each", "per unit", "apiece" or "a piece", and for the runs where it appears and the
run passed with a line of two units or more, compares the figure with the unit price and with the line's total.

usage: python3 -I -B r1_each_budget.py REPO_ROOT WORK_ROOT RACE [RACE ...]   (WORK_ROOT holds v21-replay<RACE>/)
"""
import collections
import gzip
import json
import os
import pickle
import re
import sys

sys.dont_write_bytecode = True
root, work_root = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

EACH = re.compile(r'(\d[\d,.]*)\s*(?:usd[- ]?cents|cents|pennies|pence|dollars|\$)?\s*(?:each|per (?:unit|item|piece|pair)|apiece|a piece)\b'
                  r'|\b(?:each|per (?:unit|item|piece))\b[^.?!]{0,30}?(\d[\d,.]*)', re.I)
q = [json.loads(line).get('query') or '' for line in gzip.open(os.path.join(root, 'notes/qualifying-replica/data/episodes.jsonl.gz'))]
print(f'qualifying requests: {len(q)}; with a figure and "each"/"per unit"/"apiece": {sum(1 for x in q if EACH.search(x))}')
found = collections.Counter()
examples = []
for race in [int(r) for r in sys.argv[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    n = 0
    for e in eps:
        b = e['body']
        if not b:
            continue
        texts = [(who, s.get(key)) for s in b.get('interaction') or [] for who, key in (('agent', 'message'), ('shopper', 'shopper_message'))
                 if isinstance(s.get(key), str)]
        hits = [(who, t) for who, t in texts if EACH.search(t)]
        if not hits:
            continue
        n += 1
        found[(race, hits[0][0])] += 1
        if b.get('passed') and b.get('termination_code') == 'placed_order':
            calls = E.calls_of(b)
            k = E.final_buy(calls)
            cart = E.cart_at(calls, k) if k is not None else {}
            if any(qty >= 2 for qty in cart.values()) and len(examples) < 20:
                examples.append((race, b['task_id'], hits[0][0], hits[0][1][:200], cart))
    print(f'race {race}: runs with such a message {n}')
print('by race and speaker:', dict(found))
print('passing runs with a line of 2+ units and such a message (figure against the unit price is read by hand):')
for row in examples:
    print('   ', row)
