"""The repaired cells' hearing figures after the `heard` fix (December 15): per cell and arm, points, asked, led and
heard, from saved worlds replayed through the fixed replica (`replica-i3-p1-verdicts-anthony.py` of the fork_3 session
writes the JSON), beside the figures the runs saved at the time; and whether any part's category changed.

Usage:  python3 -I -B hearing_recount.py REPLAYED_JSON RUN_ROOT
"""
import ast
import collections
import json
import os
import re
import sys

sys.dont_write_bytecode = True
replayed = json.load(open(sys.argv[1]))
root = sys.argv[2]
saved = {}
for run in sorted(os.listdir(root)):
    path = os.path.join(root, run, 'episodes.jsonl')
    if not re.match(r'K[LP]\d-', run) or not os.path.exists(path):
        continue
    for line in open(path):
        e = json.loads(line)
        v = e.get('verdict')
        v = ast.literal_eval(v) if isinstance(v, str) else v
        saved[f'{run}/{e["task"]}'] = [p for d in (v.get('details') or []) for p in (d.get('parts') or [])]
table = collections.defaultdict(collections.Counter)
changed = 0
for key, r in replayed.items():
    run = key.split('/')[0]
    cell, arm = re.match(r'(\w+)-(\w+)-s\d+$', run).groups()
    t = table[(cell, arm)]
    for p in r['parts']:
        for f in ('points', 'asked', 'led', 'heard'):
            t[f] += p.get(f) or 0
    t['whole'] += bool(r.get('complete'))
    old = saved.get(key, [])
    t['heard_saved'] += sum(p.get('heard') or 0 for p in old)
    changed += sum(1 for a, b in zip(old, r['parts']) if a.get('category') != b.get('category'))
tot = collections.Counter()
for (cell, arm), t in sorted(table.items()):
    tot.update(t)
    print(f"{cell:4} {arm:4}: points {t['points']:3}, asked {t['asked']:2}, led {t['led']:2}, heard {t['heard']:2} (saved {t['heard_saved']:2}), whole {t['whole']}")
print(f"all: points {tot['points']}, asked {tot['asked']}, heard {tot['heard']} (saved {tot['heard_saved']}), whole {tot['whole']}; part categories changed: {changed}")
